using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using ColossalFramework;
using ColossalFramework.IO;
using ColossalFramework.UI;
using UnityEngine;

namespace ClaudeBridge
{
    public enum PermissionState { Locked, SavingCheckpoint, Allowed }

    /// <summary>
    /// Invariant: no command that changes the city runs unless the player allowed it in this
    /// session AND a checkpoint save from just before that exists on disk.
    /// PlayerAllows is called only by the in-game button; no mailbox command reaches it.
    /// </summary>
    public class Permission
    {
        private const float CheckpointTimeout = 180f;
        private volatile int state = (int)PermissionState.Locked;
        private string checkpointPath;
        private float deadline;

        public PermissionState State { get { return (PermissionState)state; } }
        public string Note { get; private set; }

        public void PlayerAllows(float now)
        {
            if (State != PermissionState.Locked) return;
            string name;
            string failure = Saves.Begin("Before Claude", out name, out checkpointPath);
            if (failure != null) { Note = "Still locked: " + failure; return; }
            Note = "Checkpoint: " + name;
            deadline = now + CheckpointTimeout;
            state = (int)PermissionState.SavingCheckpoint;
        }

        public void Tick(float now)
        {
            if (State != PermissionState.SavingCheckpoint) return;
            if (!SavePanel.isSaving && Saves.Exists(checkpointPath)) state = (int)PermissionState.Allowed;
            else if (now > deadline) Revoke("checkpoint save did not finish, so building stays locked");
        }

        /// <summary>
        /// Whether the assistant may move the view, open windows and take pictures. Its own yes, apart from building: someone may want the
        /// one without the other. Given only by a click on <see cref="AskForTheScreen"/>, for this session.
        /// </summary>
        public bool Screen { get { return screen; } }
        private volatile bool screen;

        /// <summary>The words are the mod's, so the player always knows what a yes gives.</summary>
        public Question AskForTheScreen()
        {
            Question q = new Question("May I control the screen in this game? I would move the camera, open the game's views and windows, and take pictures of them. You can take it back at any time with the button in this box.",
                new string[] { "Yes, you may control the screen", "No, leave my screen to me" }, false);
            q.Answered = delegate { screen = q.Ticked(0); };
            return q;
        }

        /// <summary>The player takes back the screen alone; building stays as it is.</summary>
        public void TakeScreenBack()
        {
            screen = false;
            Note = "The screen is yours: Claude cannot move the camera, open windows or take pictures.";
        }

        public void Revoke(string why)
        {
            screen = false;
            state = (int)PermissionState.Locked;
            Note = why;
        }
    }

    /// <summary>Only ever creates new save files; an existing save is never a valid target.</summary>
    public static class Saves
    {
        public static string Begin(string prefix, out string name, out string path)
        {
            name = prefix + " " + DateTime.Now.ToString("yyyy-MM-dd HHmmss");
            path = Path.Combine(DataLocation.saveLocation, name + ".crp");
            if (File.Exists(path)) return "a save with that name already exists";
            if (SavePanel.isSaving) return "the game is already saving; try again shortly";
            SavePanel panel = UIView.library.Get<SavePanel>("SavePanel");
            if (panel == null) return "the game's save panel was not found";
            return panel.SaveGame(name) ? null : "the game refused to save";
        }

        public static bool Exists(string path)
        {
            FileInfo f = new FileInfo(path);
            return f.Exists && f.Length > 0;
        }
    }

    /// <summary>Runs one batch at a time, each command on the thread that owns what it touches.</summary>
    public class Session
    {
        private const float PollSeconds = 0.1f;
        private const long SliceMilliseconds = 25;   // keeps the simulation responsive during big batches

        public readonly Permission Permission = new Permission();
        public readonly Catalogue Catalogue = new Catalogue();
        public readonly GameTools Tools;
        public readonly Transit Transit;
        public readonly Land Land;
        public readonly Census Census;
        public readonly Sketch Sketch = Sketch.Open();
        public Picture Picture;   // a Unity component, so the loader attaches it
        public readonly Chat Chat;
        public readonly Activity Activity = new Activity();
        private readonly Mailbox mailbox = new Mailbox();
        private readonly Commands commands;
        private PermissionState lastState = PermissionState.Locked;

        private Batch batch;
        private volatile bool simulationBusy;
        private float nextPoll, nextState;

        public Session()
        {
            Tools = new GameTools(Catalogue);
            Transit = new Transit(Catalogue);
            Land = new Land(Catalogue);
            Census = new Census(Catalogue);
            Chat = new Chat(mailbox);
            commands = new Commands(this);
            mailbox.DiscardOldWork();   // work written for an earlier city must not run in this one
        }

        /// <summary>Main thread, every rendered frame (also while the simulation is paused).</summary>
        public void Tick()
        {
            float now = Time.realtimeSinceStartup;
            Permission.Tick(now);
            if (Permission.State != lastState)
            {
                lastState = Permission.State;
                if (lastState != PermissionState.SavingCheckpoint)
                    Chat.GameSays(lastState == PermissionState.Allowed ? "the player allowed building" : "building is locked: " + Permission.Note);
            }
            if (now >= nextState)
            {
                nextState = now + 1f;
                Mailbox.WriteState("state=ready\nbuilding=" + Permission.State.ToString().ToLower());
            }
            if (simulationBusy) return;
            if (batch == null)
            {
                if (now < nextPoll) return;
                nextPoll = now + PollSeconds;
                batch = mailbox.Take();
                if (batch == null) return;
            }
            if (batch.Finished)
            {
                mailbox.Reply(batch);
                batch = null;
                return;
            }
            if (commands.OnMainThread(batch.Next)) { RunOne(batch); return; }
            Activity.Sign(now);
            simulationBusy = true;
            Batch current = batch;
            Singleton<SimulationManager>.instance.AddAction(delegate { RunSlice(current); });
        }

        /// <summary>The player's button. It stops the clock as well: from here on the assistant may not even pause, so a clock it had started would run on unwatched.</summary>
        public void StoppedByPlayer()
        {
            Permission.Revoke("stopped by you, and the game is paused");
            Singleton<SimulationManager>.instance.AddAction(delegate { Singleton<SimulationManager>.instance.SimulationPaused = true; });
        }

        private void RunSlice(Batch b)
        {
            try
            {
                Stopwatch clock = Stopwatch.StartNew();
                while (!b.Finished && !commands.OnMainThread(b.Next) && clock.ElapsedMilliseconds < SliceMilliseconds) RunOne(b);
            }
            finally { simulationBusy = false; }
        }

        private void RunOne(Batch b)
        {
            string line = b.Next;
            RunAndRecord(b);
            if (commands.ChangesTheCity(line)) Activity.Did(line, b.LastOk, b.LastText, DateTime.Now.ToString("HH:mm"));
        }

        private void RunAndRecord(Batch b)
        {
            try { b.Record(true, commands.Run(b.Next)); }
            catch (Refusal r) { b.Record(false, r.Message); }
            catch (Exception e)
            {
                UnityEngine.Debug.LogException(e);
                b.Record(false, "internal " + e.GetType().Name + ": " + e.Message);
            }
        }
    }

    /// <summary>The game, the player or the request itself ruled a command out. Expected, and safe to show.</summary>
    public class Refusal : Exception { public Refusal(string why) : base(why) { } }

    /// <summary>
    /// An ordered list of commands. Later commands usually build on earlier ones, so the first
    /// refusal stops the batch; the rest are reported as skipped, never as done.
    /// </summary>
    public class Batch
    {
        public readonly string Id;
        private readonly List<string> lines;
        private readonly List<string> results = new List<string>();
        private bool stopped;

        public Batch(string id, List<string> lines) { Id = id; this.lines = lines; }
        public string Next { get { return lines[results.Count]; } }
        public bool Finished { get { return stopped || results.Count == lines.Count; } }

        public bool LastOk { get; private set; }
        public string LastText { get; private set; }

        public void Record(bool ok, string text)
        {
            LastOk = ok;
            LastText = text;
            bool asks = Next.TrimStart().StartsWith("test-", StringComparison.Ordinal);   // a test changes nothing, so nothing behind it can depend on it
            results.Add((ok ? "ok\t" : "refused\t") + text.Replace("\r", "").Replace("\n", "\\n"));
            if (!ok && !asks) stopped = true;
        }

        public string Report()
        {
            List<string> all = new List<string>(results);
            while (all.Count < lines.Count) all.Add("skipped\t");
            return string.Join("\n", all.ToArray()) + "\n";
        }
    }
}
