using System;
using System.Collections.Generic;
using System.IO;
using ColossalFramework.IO;
using UnityEngine;

namespace ClaudeBridge
{
    /// <summary>
    /// Requests and replies are files, because the client runs in WSL, which normally cannot reach
    /// a Windows loopback port, and because files expose nothing to the network. Both sides write a
    /// temporary name and rename, so a half-written file is never read.
    /// </summary>
    public class Mailbox
    {
        private static string Root { get { return Path.Combine(DataLocation.localApplicationData, "ClaudeBridge"); } }
        public static string Shots { get { return Ensure("shots"); } }
        public static string Pictures { get { return Ensure("pictures"); } }
        private static string Inbox { get { return Ensure("in"); } }
        private static string Outbox { get { return Ensure("out"); } }

        private static string Ensure(string name)
        {
            string p = Path.Combine(Root, name);
            if (!Directory.Exists(p)) Directory.CreateDirectory(p);
            return p;
        }

        private const double PresenceSeconds = 15;
        private static string Messages { get { return Ensure("messages"); } }
        private int posted;

        public void DiscardOldWork()
        {
            foreach (string f in Directory.GetFiles(Inbox, "*.req")) File.Delete(f);
            foreach (string f in Directory.GetFiles(Messages, "*.msg")) File.Delete(f);
        }

        /// <summary>Leaves one line for Claude, in order. Returns why it could not, or null.</summary>
        public string Post(string from, string text)
        {
            try
            {
                string name = DateTime.UtcNow.Ticks.ToString("D20") + "-" + (posted++).ToString("D6") + ".msg";
                WriteWhole(Path.Combine(Messages, name), "[" + from + "] " + text + "\n");
                return null;
            }
            catch (Exception e)
            {
                Debug.LogWarning("[ClaudeBridge] message not written: " + e.Message);
                return e.Message;
            }
        }

        /// <summary>Small things the player arranged, kept from one city to the next. Losing one is no reason to disturb the game.</summary>
        public static void Remember(string what, string value)
        {
            try { WriteWhole(Path.Combine(Ensure("kept"), what), value); }
            catch (Exception e) { Debug.LogWarning("[ClaudeBridge] " + what + " not kept: " + e.Message); }
        }

        public static string Recall(string what)
        {
            try { return File.ReadAllText(Path.Combine(Ensure("kept"), what)); }
            catch (Exception) { return null; }
        }

        /// <summary>The listener refreshes a file while it runs, so the player can see whether anyone is there.</summary>
        public static bool ClaudeIsListening() { return Fresh("listening", PresenceSeconds); }

        /// <summary>Whoever waits for the player refreshes this file while other commands of the assistant run.</summary>
        public static bool ClaudeIsWorking() { return Fresh("working", 5); }

        private static bool Fresh(string sign, double seconds)
        {
            FileInfo f = new FileInfo(Path.Combine(Root, sign));
            return f.Exists && (DateTime.UtcNow - f.LastWriteTimeUtc).TotalSeconds < seconds;
        }

        /// <summary>Deletes the request before running it: a crash may lose a batch but never repeats one.</summary>
        public Batch Take()
        {
            string[] files = Directory.GetFiles(Inbox, "*.req");
            if (files.Length == 0) return null;
            Array.Sort(files, StringComparer.Ordinal);
            try
            {
                string[] raw = File.ReadAllLines(files[0]);
                File.Delete(files[0]);
                List<string> lines = new List<string>();
                foreach (string l in raw) if (l.Trim().Length > 0) lines.Add(l.Trim());
                return new Batch(Path.GetFileNameWithoutExtension(files[0]), lines);
            }
            catch (IOException) { return null; }   // still held by the other side; the next poll retries
        }

        public void Reply(Batch b) { WriteWhole(Path.Combine(Outbox, b.Id + ".res"), b.Report()); }

        public static void WriteState(string text)
        {
            try
            {
                Ensure("");
                WriteWhole(Path.Combine(Root, "state"), text + "\n");
            }
            catch (Exception e) { Debug.LogWarning("[ClaudeBridge] state not written: " + e.Message); }
        }

        private static void WriteWhole(string path, string text)
        {
            string tmp = path + ".tmp";
            File.WriteAllText(tmp, text);
            if (File.Exists(path)) File.Delete(path);
            File.Move(tmp, path);
        }
    }
}
