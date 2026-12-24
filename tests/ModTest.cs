// Runs the mod's own code outside the game: whatever does not need a live Unity engine.
using System;
using System.Collections.Generic;
using ClaudeBridge;

public static class ModTest
{
    static int failed;
    static void Is(string what, bool ok) { if (!ok) failed++; Console.WriteLine((ok ? "pass  " : "FAIL  ") + what); }
    static string Refused(Action a) { try { a(); return null; } catch (Refusal r) { return r.Message; } }
    static Activity Working(Activity a, bool yes, float at) { a.Working(yes, at); return a; }
    static Args A(string line) { return new Args(line, false); }

    public static int Main()
    {
        Is("every private game member the bridge uses exists in this game version", Internals.Missing() == "");

        System.Reflection.AssemblyName self = typeof(Args).Assembly.GetName();
        Is("the mod keeps its name and version for good, because saves may refer to them", self.Name == "ClaudeBridge" && self.Version.ToString() == "0.0.0.0");
        bool stores = false;
        foreach (Type t in typeof(Args).Assembly.GetTypes())
            foreach (Type i in t.GetInterfaces()) stores |= i.Name == "ISerializableDataExtension" || i.Name == "IDataContainer";
        Is("the mod stores nothing in a save, so a city opens without it", !stores);

        Args a = A("road \"Basic Road\" -1.5 2 3 4 bend=5,6 h1=12");
        Is("quoted names stay whole", a.Word(0) == "Basic Road" && a.Count == 5);
        Is("numbers and options parse whatever the Windows locale", a.Number(1) == -1.5f && a.OptionPoint("bend").Value.y == 6f && a.Option("h1", 0) == 12f);
        Is("NaN and infinity are refused", Refused(delegate { A("x NaN").Number(0); }) != null && Refused(delegate { A("x Infinity").Number(0); }) != null);
        Is("out of range and fractional ids are refused", Refused(delegate { A("x 0").Id(0, 10); }) != null && Refused(delegate { A("x 10").Id(0, 10); }) != null && Refused(delegate { A("x 1.5").Id(0, 10); }) != null);
        Is("a number is not accepted as an enum name", Refused(delegate { A("x 5").Choice<ItemClass.Zone>(0); }) != null);

        Is("replacing homes takes a plain yes", !A("place x 1 2").Agreed("replace") && A("place x 1 2 replace=yes").Agreed("replace")
            && Refused(delegate { A("place x 1 2 replace=1").Agreed("replace"); }) != null);
        Is("every marked building is found, in any word of the mask", string.Join(",", new List<int>(Bits.Set(new ulong[] { 1UL, 0UL, 1UL << 63 | 2UL })).ConvertAll<string>(delegate(int i) { return i.ToString(); }).ToArray()) == "0,129,191");

        double[] many = new double[256];
        for (int i = 0; i < 100; i++) many[i] = i;
        double[] few = Vitals.Condense(many, 100, 48);
        double sum = 0;
        foreach (double x in few) sum += x;
        Is("a long history is shortened in order, without inventing values", few.Length == 48 && few[0] < few[47] && few[47] <= 99 && Math.Abs(sum / 48 - 49.5) < 1.5);
        Is("a short history stays as it is", Vitals.Condense(many, 3, 48).Length == 3 && Vitals.Condense(many, 3, 48)[2] == 2);

        Sketch sketch = new Sketch();
        sketch.AddNote(UnityEngine.Vector2.zero, "a");
        sketch.Hidden = true;
        bool kept = !sketch.Empty;
        sketch.Clear();
        Is("hiding a plan keeps it, and a new plan is visible", kept && sketch.Empty && !sketch.Hidden);

        Is("prose keeps quotes, = and spacing exactly", new Args("say it's \"fine\"  a=b", true).Raw == "it's \"fine\"  a=b");

        Batch b = new Batch("id", new List<string>(new string[] { "one", "two", "three" }));
        b.Record(true, "a\nb"); b.Record(false, "no");
        Is("a refusal stops the batch and the rest is reported as skipped", b.Finished && b.Report() == "ok\ta\\nb\nrefused\tno\nskipped\t\n");

        Is("a current is named after where it goes", Land.Heading(new UnityEngine.Vector2(1f, 1f)) == "runs north-east" && Land.Heading(new UnityEngine.Vector2(-1f, 0.1f)) == "runs west"
            && Land.Heading(new UnityEngine.Vector2(0f, -1f)) == "runs south" && Land.Heading(new UnityEngine.Vector2(1f, -0.1f)) == "runs east");
        Is("still water has no direction", Land.Heading(UnityEngine.Vector2.zero).Contains("stands still"));
        Is("a road's raised and sunken forms are found where the game links them", Catalogue.FormFields(typeof(RoadAI)).Count >= 4 && Catalogue.FormFields(typeof(TrainTrackAI)).Count >= 4 && Catalogue.FormFields(typeof(PowerLineAI)).Count == 0);

        Batch asks = new Batch("id", new List<string>(new string[] { "test-place A 1 2", "test-road B 1 2 3 4", "place A 1 2", "road B 1 2 3 4" }));
        asks.Record(false, "no"); asks.Record(false, "no");
        Is("a refused test lets the next one run", !asks.Finished);
        asks.Record(false, "no");
        Is("a refused building stops what follows", asks.Finished && asks.Report().Contains("skipped"));

        Is("a line that is switched off says so first", Transit.State(true, false, false, 0, true).StartsWith("switched off"));
        Is("park policies are told from the others", Land.ForParks(DistrictPolicies.Policies.MainPark)
            && !Land.ForParks(DistrictPolicies.Policies.Forest) && !Land.ForParks(DistrictPolicies.Policies.SmokeDetectors));

        Place usual = new Place(10f, 70f, 420f, 300f), far = new Place(3000f, 2000f, 900f, 700f);
        Is("the box keeps its place and size", Place.Parse(far.ToString(), usual).Equals(far));
        Is("a damaged file gives the usual box", Place.Parse("1 2 x 4", usual).Equals(usual) && Place.Parse(null, usual).Equals(usual) && Place.Parse("1 2 NaN 4", usual).Equals(usual));
        Place back = far.Within(1920f, 1080f);
        Is("the box comes back onto a smaller screen", back.X + back.Width <= 1920f && back.Y + back.Height <= 1080f && back.Width == 900f);
        Is("the box never gets too small to use", new Place(0f, 0f, 1f, 1f).Within(1920f, 1080f).Width >= Place.MinWidth);

        Reading r = new Reading();
        Is("the newest line is shown", r.Position(0f, 100f, 300f) == 200f && r.Position(200f, 100f, 400f) == 300f);
        Is("a player who scrolls up is left alone when a message comes", r.Position(50f, 100f, 400f) == 50f && !r.Following && r.Position(50f, 100f, 500f) == 50f);
        Is("back at the end, it follows again", r.Position(400f, 100f, 500f) == 400f && r.Following && r.Position(400f, 100f, 600f) == 500f);
        r.Position(0f, 100f, 600f);
        r.ToTheEnd();
        Is("who writes sees the end again", r.Position(0f, 100f, 600f) == 500f);
        Is("resizing keeps the newest line in view", r.Position(500f, 250f, 600f) == 350f);

        Question one = Question.Parse("one\tBuild it?\\nIt costs 5,040.\tYes, build\tWait"), several = Question.Parse("many\tWhat first?\tParks\tSchool\tBus");
        Is("a question keeps its lines and its answers", one.Text == "Build it?\nIt costs 5,040." && one.Options.Length == 2 && !one.Several && several.Several && several.Options[2] == "Bus");
        one.Tick(0); one.Tick(1);
        Is("one answer replaces the other", one.Answer == "Wait");
        Is("nothing ticked is no answer", several.Answer == null);
        several.Tick(2); several.Tick(0); several.Tick(1); several.Tick(1);
        Is("several answers go together, in the order asked", several.Answer == "Parks; Bus");
        Is("a question without a choice is refused", Refused(delegate { Question.Parse("one\tBuild it?\tYes"); }) != null && Refused(delegate { Question.Parse("Build it?"); }) != null
            && Refused(delegate { Question.Parse("one\tBuild it?\tYes\tYes"); }) != null && Refused(delegate { Question.Parse("one\tQ?\t1\t2\t3\t4\t5\t6\t7"); }) != null);
        Chat chat = new Chat(null);
        chat.ClaudeAsks(one);
        chat.ClaudeSays("Meanwhile the city runs.");
        Is("a question waits while the talk goes on", one.Open);
        chat.ClaudeAsks(several);
        Is("a newer question closes the older", !one.Open && several.Open && chat.Messages.Count == 3 && chat.Messages[0].Who == Speaker.Claude);
        for (int i = 0; i < 100; i++) chat.ClaudeSays("line " + i);
        Is("the newest messages are kept", chat.Messages.Count == 60 && chat.Messages[59].Text == "line 99");
        Is("a long answer gets a second line", Card.Lines(10, 300f) == 1 && Card.Lines(80, 250f) > 1);
        Is("upkeep reads as the game shows it", GameTools.Weekly(20000) == "32" && GameTools.Weekly(200) == "0.32");

        Is("a line names the first thing that keeps it from running", Transit.State(false, true, true, 0, false) == "not closed" && Transit.State(true, true, false, 3, false).StartsWith("no way")
            && Transit.State(true, false, true, 0, false).StartsWith("finding") && Transit.State(true, false, false, 0, false).Contains("depot") && Transit.State(true, false, false, 2, false) == "running");

        Activity act = new Activity();
        Is("with nothing said it waits for the player", act.Line(0f, true) == "Waiting for you.");
        act.Doing("Planning Hill Lane", 100f);
        Is("work is shown, and for how long", act.Line(110f, true) == "Planning Hill Lane" && act.Line(230f, true) == "Planning Hill Lane (2 min)");
        Is("old words are not believed", act.Line(100f + Activity.Quiet + 1f, true).StartsWith("Quiet for 5 min"));
        act.Sign(390f);
        Is("any command shows that work goes on", act.Line(400f, true) == "Planning Hill Lane (5 min)");
        Is("away is said whatever was claimed", act.Line(400f, false).StartsWith("Away"));
        Is("work outside the game shows without a word", Working(act, true, 1000f).Line(1000f + 1f, true) == "Planning Hill Lane (15 min)" && act.Busy(1001f, true));
        act.Doing("Waiting for your answer", 1002f);
        Is("an open question does not hide other work", act.Line(1130f, true) == "Busy outside the game (2 min). Waiting for your answer" && act.Busy(1130f, true));
        Is("waiting for an answer is not busy", !Working(act, false, 1131f).Busy(1131f, true) && act.Line(1131f, true) == "Waiting for your answer (2 min)");
        act.Doing("", 1140f);
        Is("nothing said and nothing running is not busy", !act.Busy(1141f, true) && Working(act, true, 1142f).Line(1143f, true) == "Busy outside the game" && !act.Busy(1143f, false));
        Is("an empty list says so", act.Steps(6) == "Nothing built or changed yet.");
        act.Did("road \"Basic Road\" 0 0 9 9", true, "cost=1", "10:00");
        act.Did("road \"Basic Road\" 9 9 20 20", true, "cost=1", "10:01");
        act.Did("place \"High School\" 5 5", false, "NotEnoughMoney\nmore", "10:02");
        act.Did("status", true, "", "10:03");
        Is("steps are the commands, newest first, repeats counted, refusals told", act.Steps(6) == "10:02  Build High School: refused, NotEnoughMoney\n10:01  Build Basic Road (2 times)");
        Is("only as many steps as asked for", act.Steps(1) == "10:02  Build High School: refused, NotEnoughMoney");
        foreach (string verb in new string[] { "road", "place", "zone", "upgrade-road", "plant", "district", "policy", "line", "remove-line", "remove-road", "remove-building", "buy-tile", "tax", "budget", "take-loan", "repay-loan", "time", "save", "close-milestone" })
            Is("'" + verb + "' has words for the player", Activity.Describe(verb) != null);

        Is("a one-way road is listed the way its traffic runs", !Commands.RunsBack(NetInfo.Direction.Forward, false) && Commands.RunsBack(NetInfo.Direction.Forward, true)
            && Commands.RunsBack(NetInfo.Direction.Backward, false) && !Commands.RunsBack(NetInfo.Direction.Backward, true));
        Is("a two-way road and a pipe have no way", !Commands.RunsBack(NetInfo.Direction.Both, true) && !Commands.RunsBack(NetInfo.Direction.None, true));

        Is("the city's own buildings declare their places to work", Census.WorkFields(typeof(SchoolAI)).Count == 4 && Census.WorkFields(typeof(PowerPlantAI)).Count == 4 && Census.WorkFields(typeof(ParkAI)).Count == 0);
        Permission p = new Permission();
        Is("permission starts locked", p.State == PermissionState.Locked);
        p.Tick(0f); p.Tick(1e9f);
        Is("time alone never grants permission", p.State == PermissionState.Locked);

        Commands c = CommandsWithoutAGame();
        string[] changing = { "road", "place", "zone", "upgrade-road", "plant", "district", "policy", "line", "remove-line", "remove-road", "remove-building", "buy-tile", "tax", "budget", "take-loan", "repay-loan", "time", "save", "close-milestone" };
        foreach (string verb in changing)
        {
            string why = Refused(delegate { c.Run(verb); });
            Is("locked: '" + verb + "' is refused", why != null && why.StartsWith("building is locked"));
        }
        string[] showing = { "look", "shot", "overlay", "sketch-line", "sketch-area", "sketch-note", "picture", "milestone-window" };
        foreach (string verb in showing)
        {
            string why = Refused(delegate { c.Run(verb); });
            Is("without the player's yes '" + verb + "' leaves the screen alone", why != null && why.StartsWith("the screen is the player's"));
        }
        Permission view = new Permission();
        Question may = view.AskForTheScreen();
        Is("asking is not a yes", !view.Screen);
        may.Tick(1); may.Answered();
        Is("a no is a no", !view.Screen);
        may = view.AskForTheScreen(); may.Tick(0); may.Answered();
        Is("only the click on yes gives the screen, and it does not allow building", view.Screen && view.State == PermissionState.Locked);
        view.Revoke("stopped");
        may = view.AskForTheScreen(); may.Tick(0); may.Answered(); view.TakeScreenBack();
        Is("the screen can be taken back alone, also while building is locked, and the box says so", !view.Screen && view.Note.Contains("yours") && view.State == PermissionState.Locked);
        Is("the button that stops takes the screen back too", !view.Screen);

        string known = Refused(delegate { c.Run("nonsense"); });
        foreach (string verb in known.Substring(known.IndexOf("known: ") + 7).Split(new string[] { ", " }, StringSplitOptions.None))
        {
            bool listed = Array.IndexOf(changing, verb) >= 0;
            bool observer = Array.IndexOf(new string[] { "status", "tiles", "survey", "networks", "buildings", "map-roads", "map-buildings", "map-people", "map-traffic", "reach", "problems", "loans", "trees", "resources", "districts", "inspect", "milestone", "sketch-clear", "stats", "history", "test-road", "test-place", "lines", "test-line", "levers", "view", "map-zones", "say", "ask", "ask-screen", "current", "doing" }, verb) >= 0;
            bool shows = Array.IndexOf(showing, verb) >= 0;
            Is("'" + verb + "' is deliberately classed as changing, showing or observing", (listed ? 1 : 0) + (observer ? 1 : 0) + (shows ? 1 : 0) == 1);
        }
        Console.WriteLine(failed == 0 ? "all passed" : failed + " failed");
        return failed;
    }

    // A session without its constructor, which needs a loaded city; only its locked Permission is real.
    static Commands CommandsWithoutAGame()
    {
        Session s = (Session)System.Runtime.Serialization.FormatterServices.GetUninitializedObject(typeof(Session));
        typeof(Session).GetField("Permission").SetValue(s, new Permission());
        return new Commands(s);
    }
}
