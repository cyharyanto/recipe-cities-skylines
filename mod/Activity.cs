using System;
using System.Collections.Generic;

namespace ClaudeBridge
{
    /// <summary>
    /// What the assistant is doing, for a player who sees only the game. The steps come from the commands that really ran, so they
    /// cannot claim work that never happened. The line on top is the assistant's own word, and it says so when that word is old.
    /// Written on the simulation thread and the main thread, read on the main thread.
    /// </summary>
    public class Activity
    {
        public const float Quiet = 300f;   // seconds without a sign of life before "doing" is no longer believed
        private const int Kept = 40;
        private class Step { public string Time, What, Detail; public int Times; }
        private readonly LinkedList<Step> steps = new LinkedList<Step>();   // the newest first
        private string now = "";
        private float since, lastSign, workSince = -1f;
        private int version;

        public int Version { get { lock (steps) return version; } }

        /// <summary>The assistant's own word for what it does; empty when it is done and waits for the player.</summary>
        public void Doing(string text, float at)
        {
            lock (steps)
            {
                if (text != now) since = at;
                now = text;
                lastSign = at;
                version++;
            }
        }

        /// <summary>Any command at all shows that someone is at work.</summary>
        public void Sign(float at) { lock (steps) lastSign = at; }

        /// <summary>One command that changed the city, or was meant to. The same thing several times in a row is one step.</summary>
        public void Did(string line, bool ok, string reply, string clock)
        {
            string what = Describe(line);
            if (what == null) return;
            string detail = ok ? "" : ": refused, " + FirstLine(reply);
            lock (steps)
            {
                Step last = steps.Count > 0 ? steps.First.Value : null;
                if (last != null && last.What == what && last.Detail == detail) { last.Times++; last.Time = clock; }
                else steps.AddFirst(new Step { Time = clock, What = what, Detail = detail, Times = 1 });
                while (steps.Count > Kept) steps.RemoveLast();
                version++;
            }
        }

        public string Steps(int count)
        {
            lock (steps)
            {
                List<string> t = new List<string>();
                foreach (Step s in steps)
                {
                    if (t.Count == count) break;
                    t.Add(s.Time + "  " + s.What + (s.Times > 1 ? " (" + s.Times + " times)" : "") + s.Detail);
                }
                return t.Count == 0 ? "Nothing built or changed yet." : string.Join("\n", t.ToArray());
            }
        }

        /// <summary>Told again and again: whether a command runs that cannot be seen in the game.</summary>
        public void Working(bool yes, float at)
        {
            lock (steps)
            {
                if (!yes) { workSince = -1f; return; }
                if (workSince < 0f) workSince = at;
                lastSign = at;
            }
        }

        /// <summary>Busy means seen at work, or heard of a moment ago; never only promised.</summary>
        public bool Busy(float at, bool present) { lock (steps) return present && (workSince >= 0f || (now != "" && !Awaiting && at - lastSign <= Quiet)); }

        private bool Awaiting { get { return now.StartsWith("Waiting"); } }

        /// <summary>The line on top. 'present' is whether anyone listens to the player at all.</summary>
        public string Line(float at, bool present)
        {
            lock (steps)
            {
                if (!present) return "Away. Your messages wait until Claude is back.";
                if (workSince >= 0f && (now == "" || Awaiting))   // a question may be open while other work goes on
                    return "Busy outside the game" + (at - workSince >= 60f ? " (" + Ago(at - workSince) + ")" : "") + (Awaiting ? ". " + now : "");
                if (now == "") return "Waiting for you.";
                if (at - lastSign > Quiet) return "Quiet for " + Ago(at - lastSign) + ". Last: " + now;
                return now + (at - since >= 60f ? " (" + Ago(at - since) + ")" : "");
            }
        }

        private static string Ago(float seconds) { return (int)(seconds / 60f) + " min"; }

        private static string FirstLine(string s)
        {
            int end = s.IndexOf('\n');
            s = end < 0 ? s : s.Substring(0, end);
            return s.Length > 90 ? s.Substring(0, 87) + "..." : s;
        }

        /// <summary>A command in the player's words, or null for one that is not worth a line.</summary>
        public static string Describe(string line)
        {
            List<string> w = Text.Words(line);
            if (w.Count == 0) return null;
            string first = w.Count > 1 ? w[1] : "";
            switch (w[0])
            {
                case "road": case "place": return "Build " + first;
                case "zone": return first == "Unzoned" ? "Keep land free" : "Zone " + first;
                case "upgrade-road": return "Change a road to " + (w.Count > 2 ? w[2] : "another kind");
                case "plant": return "Plant " + first;
                case "district": return "Draw the district " + first;
                case "policy": return "Switch " + (w.Count > 3 ? w[2] + " " + w[3] : "a policy");
                case "remove-road": return "Remove a road, pipe or line";
                case "line": return "Draw a transport line";
                case "remove-line": return "Take a transport line away";
                case "remove-building": return "Remove a building";
                case "buy-tile": return "Buy land";
                case "tax": return "Set the " + first + " tax to " + (w.Count > 2 ? w[2] : "?") + "%";
                case "budget": return "Set the " + first + " budget to " + (w.Count > 2 ? w[2] : "?") + "%";
                case "take-loan": return "Take a loan";
                case "repay-loan": return "Repay a loan";
                case "time": return first == "0" ? "Pause the game" : "Let time run";
                case "save": return "Save the city under a new name";
                case "close-milestone": return "Close the milestone window";
                default: return null;
            }
        }
    }
}
