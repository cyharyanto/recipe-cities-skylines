// Runs the mod's own code outside the game: whatever does not need a live Unity engine.
using System;
using System.Collections.Generic;
using ClaudeBridge;

public static class ModTest
{
    static int failed;
    static void Is(string what, bool ok) { if (!ok) failed++; Console.WriteLine((ok ? "pass  " : "FAIL  ") + what); }
    static string Refused(Action a) { try { a(); return null; } catch (Refusal r) { return r.Message; } }
    static Args A(string line) { return new Args(line, false); }

    public static int Main()
    {
        Is("every private game member the bridge uses exists in this game version", Internals.Missing() == "");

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
        Is("raised and sunken forms are told from roads", Catalogue.IsForm("Medium Road Tunnel Bus") && Catalogue.IsForm("Gravel Road Bridge") && !Catalogue.IsForm("Medium Road") && !Catalogue.IsForm("Water Pipe"));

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

        Permission p = new Permission();
        Is("permission starts locked", p.State == PermissionState.Locked);
        p.Tick(0f); p.Tick(1e9f);
        Is("time alone never grants permission", p.State == PermissionState.Locked);

        Commands c = CommandsWithoutAGame();
        string[] changing = { "road", "place", "zone", "upgrade-road", "plant", "district", "policy", "remove-road", "remove-building", "buy-tile", "tax", "budget", "take-loan", "repay-loan", "time", "save", "close-milestone" };
        foreach (string verb in changing)
        {
            string why = Refused(delegate { c.Run(verb); });
            Is("locked: '" + verb + "' is refused", why != null && why.StartsWith("building is locked"));
        }
        string known = Refused(delegate { c.Run("nonsense"); });
        foreach (string verb in known.Substring(known.IndexOf("known: ") + 7).Split(new string[] { ", " }, StringSplitOptions.None))
        {
            bool listed = Array.IndexOf(changing, verb) >= 0;
            bool observer = Array.IndexOf(new string[] { "status", "tiles", "survey", "networks", "buildings", "map-roads", "map-buildings", "problems", "loans", "trees", "resources", "districts", "inspect", "milestone", "sketch-line", "sketch-area", "sketch-note", "sketch-clear", "picture", "stats", "history", "overlay", "test-road", "test-place", "look", "shot", "say", "current" }, verb) >= 0;
            Is("'" + verb + "' is deliberately classed as changing or observing", listed ^ observer);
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
