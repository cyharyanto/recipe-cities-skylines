using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using ColossalFramework;
using ColossalFramework.UI;
using UnityEngine;

namespace ClaudeBridge
{
    public static class Text
    {
        public static string N(double v) { return v.ToString("0.#", CultureInfo.InvariantCulture); }

        /// <summary>Splits on blanks; double quotes keep names such as "Basic Road" whole.</summary>
        public static List<string> Words(string line)
        {
            List<string> words = new List<string>();
            StringBuilder w = new StringBuilder();
            bool quoted = false, any = false;
            foreach (char c in line)
            {
                if (c == '"') { quoted = !quoted; any = true; }
                else if (char.IsWhiteSpace(c) && !quoted) { if (any) words.Add(w.ToString()); w.Length = 0; any = false; }
                else { w.Append(c); any = true; }
            }
            if (quoted) throw new Refusal("unclosed quote");
            if (any) words.Add(w.ToString());
            return words;
        }
    }

    /// <summary>The positional words and key=value options of one command.</summary>
    public class Args
    {
        private readonly List<string> words = new List<string>();
        private readonly Dictionary<string, string> options = new Dictionary<string, string>();

        /// <summary>Everything after the verb, untouched. Prose is not split into words or options.</summary>
        public readonly string Raw;

        public Args(string line, bool prose)
        {
            int gap = line.IndexOfAny(new char[] { ' ', '\t' });
            Raw = gap < 0 ? "" : line.Substring(gap + 1).Trim();
            if (prose) return;
            List<string> all = Text.Words(line);
            for (int i = 1; i < all.Count; i++)
            {
                int eq = all[i].IndexOf('=');
                if (eq > 0) options[all[i].Substring(0, eq)] = all[i].Substring(eq + 1);
                else words.Add(all[i]);
            }
        }

        public int Count { get { return words.Count; } }
        public string Word(int i) { if (i >= words.Count) throw new Refusal("missing argument " + (i + 1)); return words[i]; }
        public string Word(int i, string otherwise) { return i < words.Count ? words[i] : otherwise; }
        public float Number(int i) { return Parse(Word(i)); }
        public float Option(string key, float otherwise) { return options.ContainsKey(key) ? Parse(options[key]) : otherwise; }

        /// <summary>True only for key=yes. Anything else that was written is a mistake worth hearing about.</summary>
        public bool Agreed(string key)
        {
            if (!options.ContainsKey(key)) return false;
            if (options[key] != "yes") throw new Refusal(key + " can only be 'yes'");
            return true;
        }

        public Vector2 Point(int i) { return new Vector2(Number(i), Number(i + 1)); }

        /// <summary>All remaining words as x z pairs.</summary>
        public Vector2[] Points(int from)
        {
            if (words.Count <= from || (words.Count - from) % 2 != 0) throw new Refusal("points come as pairs: X Z X Z ...");
            Vector2[] p = new Vector2[(words.Count - from) / 2];
            for (int i = 0; i < p.Length; i++) p[i] = Point(from + 2 * i);
            return p;
        }

        public Vector2? OptionPoint(string key)
        {
            if (!options.ContainsKey(key)) return null;
            string[] p = options[key].Split(',');
            if (p.Length != 2) throw new Refusal(key + " needs x,z");
            return new Vector2(Parse(p[0]), Parse(p[1]));
        }

        public int Whole(int i, int min, int max)
        {
            float v = Number(i);
            if (v != Mathf.Floor(v) || v < min || v > max) throw new Refusal(Word(i) + " must be a whole number from " + min + " to " + max);
            return (int)v;
        }

        public ushort Id(int i, int size) { return (ushort)Whole(i, 1, size - 1); }

        public Rect Area(int i)
        {
            Vector2 a = Point(i), b = Point(i + 2);
            return Rect.MinMaxRect(Mathf.Min(a.x, b.x), Mathf.Min(a.y, b.y), Mathf.Max(a.x, b.x), Mathf.Max(a.y, b.y));
        }

        public T Choice<T>(int i)
        {
            foreach (string n in Enum.GetNames(typeof(T)))
                if (string.Equals(n, Word(i), StringComparison.OrdinalIgnoreCase)) return (T)Enum.Parse(typeof(T), n);
            throw new Refusal("'" + Word(i) + "' is not one of: " + string.Join(", ", Enum.GetNames(typeof(T))));
        }

        private static float Parse(string s)
        {
            float v;
            if (!float.TryParse(s, NumberStyles.Float, CultureInfo.InvariantCulture, out v) || float.IsNaN(v) || float.IsInfinity(v))
                throw new Refusal("'" + s + "' is not a number");
            return v;
        }
    }

    public delegate string Handler(Args a);

    public class Commands
    {
        // Observes commands work while locked. Changes commands need the player's permission.
        private enum Switch { Off, On }
        private enum Leaf { Open, Next, Previous, Close }
        // Shows commands take the player's screen, so they need its owner's yes, whether building is allowed or not.
        private enum Effect { Observes, Shows, Changes }
        private class Entry { public Effect Effect; public bool Main, Prose; public Handler Run; }

        private const int MaxRows = 400;   // a reply a reader can still use
        private readonly Dictionary<string, Entry> table = new Dictionary<string, Entry>();
        private readonly Session session;

        public Commands(Session s)
        {
            session = s;
            Observe("status", Status);
            Observe("tiles", Tiles);
            Observe("survey", Survey);
            // These lists say what a locked thing waits for, and the game puts that into words only on the main thread.
            ObserveMain("networks", delegate(Args a) { return List(s.Catalogue.Networks, a); });
            ObserveMain("buildings", delegate(Args a) { return List(s.Catalogue.Buildings, a); });
            Observe("map-roads", MapNetworks);
            Observe("map-buildings", MapBuildings);
            Observe("problems", Problems);
            Observe("loans", Loans);
            Observe("stats", delegate(Args a) { return Vitals.Now(); });
            Observe("history", delegate(Args a) { return Vitals.History(); });
            ObserveMain("trees", delegate(Args a) { return List(s.Catalogue.Trees, a); });
            Observe("map-people", delegate(Args a) { return Rows(Census.PeopleHeader, delegate(Action<string> row) { s.Census.People(a.Area(0), row); }); });
            Observe("map-traffic", delegate(Args a) { return Rows(Census.TrafficHeader, delegate(Action<string> row) { s.Census.Traffic(a.Area(0), (int)a.Option("least", 0f), row); }); });
            Observe("reach", delegate(Args a) { ImmaterialResourceManager.Resource kind = a.Choice<ImmaterialResourceManager.Resource>(0);
                return Land.Grid(a.Area(1), a.Option("step", 80f), delegate(UnityEngine.Vector3 p) { return Census.Reach(kind, p); }); });
            Observe("resources", delegate(Args a) { return s.Land.Resources(a.Choice<Land.Resource>(0), a.Area(1), a.Option("step", 120f)); });
            Observe("current", delegate(Args a) { return s.Land.Current(a.Point(0), a.Option("reach", 300f)); });
            Observe("districts", delegate(Args a) { return s.Land.Districts(); });
            Observe("test-road", delegate(Args a) { return Network(a, true); });
            Observe("test-place", delegate(Args a) { return Place(a, true); });
            Observe("levers", Levers);
            ObserveMain("view", delegate(Args a) { CameraController c = ToolsModifierControl.cameraController;
                return Text.N(c.m_targetPosition.x) + "," + Text.N(c.m_targetPosition.z) + " size=" + Text.N(c.m_targetSize); });
            Observe("map-zones", delegate(Args a) { return Rows("square | x,z | kind | cells", delegate(Action<string> row) { s.Tools.Zoned(a.Area(0), row); }); });
            Observe("lines", delegate(Args a) { return s.Transit.Lines(); });
            Observe("test-line", delegate(Args a) { return s.Transit.Line(a.Choice<TransportInfo.TransportType>(0), a.Points(1), true); });
            Show("look", Look);
            Show("shot", Shot);
            Show("overlay", Overlay);
            Show("sketch-line", delegate(Args a) { return s.Sketch.Add(a.Word(0), a.Number(1), a.Points(2), false); });
            Show("sketch-area", delegate(Args a) { return s.Sketch.Add(a.Word(0), a.Number(1), a.Points(2), true); });
            Show("sketch-note", delegate(Args a) { return s.Sketch.AddNote(a.Point(0), a.Word(2)); });
            Show("picture", delegate(Args a) { return a.Count == 0 ? s.Picture.Close() : s.Picture.Open(a.Word(0)); });
            ObserveMain("sketch-clear", delegate(Args a) { s.Sketch.Clear(); return "cleared"; });
            ObserveMain("inspect", Inspect);
            ObserveMain("milestone", Milestone);
            Show("milestone-window", MilestoneWindow);
            ObserveMain("say", delegate(Args a)
            {
                if (a.Raw == "") throw new Refusal("nothing to say");
                s.Chat.ClaudeSays(a.Raw.Replace("\\n", "\n"));
                return "said";
            });
            table["say"].Prose = true;
            ObserveMain("ask", delegate(Args a) { s.Chat.ClaudeAsks(Question.Parse(a.Raw)); return "asked"; });
            table["ask"].Prose = true;
            ObserveMain("ask-screen", delegate(Args a)
            {
                if (s.Permission.Screen) return "the player has already said yes";
                s.Chat.ClaudeAsks(s.Permission.AskForTheScreen());
                return "asked";
            });
            ObserveMain("doing", delegate(Args a) { s.Activity.Doing(a.Raw, Time.realtimeSinceStartup); return a.Raw == "" ? "waiting for the player" : "shown"; });
            table["doing"].Prose = true;

            Change("road", delegate(Args a) { return Network(a, false); });
            Change("place", delegate(Args a) { return Place(a, false); });
            Change("line", delegate(Args a) { return s.Transit.Line(a.Choice<TransportInfo.TransportType>(0), a.Points(1), false); });
            Change("remove-line", delegate(Args a) { return s.Transit.Remove(a.Id(0, Singleton<TransportManager>.instance.m_lines.m_buffer.Length)); });
            Change("zone", delegate(Args a) { return s.Tools.Zone(a.Choice<ItemClass.Zone>(0), a.Area(1)); });
            Change("upgrade-road", delegate(Args a) { return s.Tools.Upgrade(a.Id(0, Singleton<NetManager>.instance.m_segments.m_buffer.Length), Catalogue.Find(s.Catalogue.Networks, a.Word(1)), a.Agreed("replace")); });
            Change("plant", delegate(Args a) { return s.Land.Plant(Catalogue.Find(s.Catalogue.Trees, a.Word(0)), a.Area(1), a.Option("spacing", 16f)); });
            Change("district", delegate(Args a) { return s.Land.PaintDistrict(a.Word(0), a.Area(1)); });
            Change("policy", delegate(Args a) { return s.Land.SetPolicy(a.Whole(0, 0, 127), a.Choice<DistrictPolicies.Policies>(1), a.Choice<Switch>(2) == Switch.On); });
            Change("remove-road", delegate(Args a) { return s.Tools.RemoveSegment(a.Id(0, Singleton<NetManager>.instance.m_segments.m_buffer.Length)); });
            Change("remove-building", delegate(Args a) { return s.Tools.RemoveBuilding(a.Id(0, Singleton<BuildingManager>.instance.m_buildings.m_buffer.Length)); });
            Change("buy-tile", delegate(Args a) { return s.Tools.BuyTile(a.Whole(0, 0, 4), a.Whole(1, 0, 4)); });
            Change("tax", Tax);
            Change("budget", Budget);
            Change("take-loan", TakeLoan);
            Change("repay-loan", RepayLoan);
            Change("time", TimeFlow);
            ChangeMain("save", Save);
            ChangeMain("close-milestone", CloseMilestone);
        }

        private void Observe(string n, Handler h) { Add(n, Effect.Observes, false, h); }
        private void ObserveMain(string n, Handler h) { Add(n, Effect.Observes, true, h); }
        private void Show(string n, Handler h) { Add(n, Effect.Shows, true, h); }
        private void Change(string n, Handler h) { Add(n, Effect.Changes, false, h); }
        private void ChangeMain(string n, Handler h) { Add(n, Effect.Changes, true, h); }
        private void Add(string n, Effect e, bool main, Handler h) { table[n] = new Entry { Effect = e, Main = main, Run = h }; }

        private static string Verb(string line) { return line.Split(' ', '\t')[0]; }

        public bool OnMainThread(string line)
        {
            Entry e;
            return table.TryGetValue(Verb(line), out e) && e.Main;
        }

        public bool ChangesTheCity(string line)
        {
            Entry e;
            return table.TryGetValue(Verb(line), out e) && e.Effect == Effect.Changes;
        }

        /// <summary>The single gate: every command passes here, and permission is read again for each one.</summary>
        public string Run(string line)
        {
            Entry e;
            if (!table.TryGetValue(Verb(line), out e))
            {
                string[] known = new string[table.Count];
                table.Keys.CopyTo(known, 0);
                throw new Refusal("unknown command; known: " + string.Join(", ", known));
            }
            if (e.Effect == Effect.Changes && session.Permission.State != PermissionState.Allowed)
                throw new Refusal("building is locked; the player unlocks it with the button at the top left of the game");
            if (e.Effect == Effect.Shows && !session.Permission.Screen)
                throw new Refusal("the screen is the player's; ask once with ask-screen, and go on without it until they say yes");
            return e.Run(new Args(line, e.Prose));
        }

        private string Network(Args a, bool test)
        {
            return session.Tools.Network(Catalogue.Find(session.Catalogue.Networks, a.Word(0)), a.Point(1), a.Point(3),
                a.OptionPoint("bend"), a.Option("h1", 0f), a.Option("h2", 0f), a.Agreed("replace"), test);
        }

        private string Place(Args a, bool test)
        {
            return session.Tools.Place(Catalogue.Find(session.Catalogue.Buildings, a.Word(0)), a.Number(1), a.Number(2), a.Option("angle", 0f), a.Agreed("replace"), test);
        }

        private string Status(Args a)
        {
            District d = Singleton<DistrictManager>.instance.m_districts.m_buffer[0];
            ZoneManager z = Singleton<ZoneManager>.instance;
            SimulationManager sim = Singleton<SimulationManager>.instance;
            return "city=" + sim.m_metaData.m_CityName + " date=" + sim.m_metaData.m_currentDateTime.ToString("yyyy-MM-dd") + " game=" + sim.m_metaData.m_gameInstanceIdentifier +
                " paused=" + (sim.ForcedSimulationPaused ? "by-a-game-window" : sim.SimulationPaused.ToString()) + " speed=" + sim.SelectedSimulationSpeed +
                " drives=" + (sim.m_metaData.m_invertTraffic == SimulationMetaData.MetaBool.True ? "left" : "right") +
                " building=" + session.Permission.State + " screen=" + (session.Permission.Screen ? "Allowed" : "Locked") + " money=" + GameTools.Money(Singleton<EconomyManager>.instance.LastCashAmount) +
                " weekly-balance=" + GameTools.Money(Singleton<EconomyManager>.instance.LastCashDelta) +
                "\npopulation=" + d.m_populationData.m_finalCount + " happiness=" + d.m_finalHappiness + " unemployment%=" + d.GetUnemployment() + " crime=" + d.m_finalCrimeRate +
                "\ndemand residential=" + z.m_residentialDemand + " commercial=" + z.m_commercialDemand + " workplace=" + z.m_workplaceDemand +
                "\nelectricity used/capacity=" + d.GetElectricityConsumption() + "/" + d.GetElectricityCapacity() +
                " water=" + d.GetWaterConsumption() + "/" + d.GetWaterCapacity() + " sewage=" + d.GetSewageAccumulation() + "/" + d.GetSewageCapacity() +
                " garbage=" + d.GetGarbageAccumulation() + "/" + d.GetIncinerationCapacity() + " landfill=" + d.GetGarbageAmount() + "/" + d.GetGarbageCapacity();
        }

        private string Tiles(Args a)
        {
            GameAreaManager m = Singleton<GameAreaManager>.instance;
            StringBuilder t = new StringBuilder("x z state minx minz maxx maxz price");
            for (int z = 0; z < 5; z++)
                for (int x = 0; x < 5; x++)
                {
                    float x0, z0, x1, z1;
                    m.GetAreaBounds(x, z, out x0, out z0, out x1, out z1);
                    bool owned = m.IsUnlocked(x, z), can = !owned && m.CanUnlock(x, z);
                    t.Append("\n" + x + " " + z + " " + (owned ? "owned" : can ? "buyable" : "closed") + " " + Text.N(x0) + " " + Text.N(z0) + " " + Text.N(x1) + " " + Text.N(z1) +
                        " " + (can ? GameTools.Money(m.CalculateTilePrice(m.GetTileIndex(x, z))) : "-"));
                }
            return t.ToString();
        }

        /// <summary>Ground heights on a grid, north at the top. ~ marks water, x marks land the city does not own.</summary>
        private string Survey(Args a)
        {
            Rect r = a.Area(0);
            float step = a.Option("step", 80f);
            if (step < 8f) throw new Refusal("step must be at least 8");
            int nx = Mathf.FloorToInt(r.width / step) + 1, nz = Mathf.FloorToInt(r.height / step) + 1;
            if (nx * nz > 4000) throw new Refusal((nx * nz) + " samples is too many; use a larger step or a smaller area");
            TerrainManager terrain = Singleton<TerrainManager>.instance;
            StringBuilder t = new StringBuilder("columns x from " + Text.N(r.xMin) + " every " + Text.N(step));
            for (int j = nz - 1; j >= 0; j--)
            {
                float z = r.yMin + j * step;
                t.Append("\nz=" + Text.N(z) + ":");
                for (int i = 0; i < nx; i++)
                {
                    float x = r.xMin + i * step;
                    Vector3 p = new Vector3(x, 0f, z);
                    string mark = terrain.HasWater(new Vector2(x, z)) ? "~" : Singleton<GameAreaManager>.instance.PointOutOfArea(p) ? "x" : "";
                    t.Append(" " + Mathf.RoundToInt(terrain.SampleRawHeightSmooth(p)) + mark);
                }
            }
            return t.ToString();
        }

        private string List<T>(SortedDictionary<string, T> all, Args a) where T : PrefabInfo
        {
            string filter = a.Word(0, "").ToLowerInvariant();
            bool buildable = a.Agreed("unlocked");
            return Rows("name | service | cost | state", delegate(Action<string> row)
            {
                foreach (KeyValuePair<string, T> e in all)
                {
                    // Raised and sunken forms of a road carry no milestone of their own, so they look unlocked before the road itself is.
                    if (buildable && (!Catalogue.Unlocked(e.Value) || session.Catalogue.IsForm(e.Value))) continue;
                    string service = e.Value.GetService() + "/" + e.Value.GetSubService();
                    if (e.Key.ToLowerInvariant().Contains(filter) || service.ToLowerInvariant().Contains(filter))
                        row(e.Key + " | " + service + " | " + GameTools.Money(e.Value.GetConstructionCost()) + " | " + (Catalogue.Unlocked(e.Value) ? "unlocked" : "locked" + WaitsFor(e.Value.GetUnlockMilestone())));
                }
            });
        }

        private string MapNetworks(Args a)
        {
            Rect r = a.Area(0);
            return Rows("id | name | x1,z1 | x2,z2", delegate(Action<string> row)
            {
                NetManager m = Singleton<NetManager>.instance;
                for (int i = 1; i < m.m_segments.m_buffer.Length; i++)
                {
                    NetSegment s = m.m_segments.m_buffer[i];
                    if ((s.m_flags & NetSegment.Flags.Created) == 0) continue;
                    Vector3 p = m.m_nodes.m_buffer[s.m_startNode].m_position, q = m.m_nodes.m_buffer[s.m_endNode].m_position;
                    if (RunsBack(LaneDirections(s.Info), (s.m_flags & NetSegment.Flags.Invert) != 0)) { Vector3 t = p; p = q; q = t; }   // one-way roads are listed the way their traffic runs
                    if (r.Contains(new Vector2(p.x, p.z)) || r.Contains(new Vector2(q.x, q.z)))
                        row(i + " | " + session.Catalogue.NameOf(s.Info) + " | " + Text.N(p.x) + "," + Text.N(p.z) + " | " + Text.N(q.x) + "," + Text.N(q.z));
                }
            });
        }

        private static NetInfo.Direction LaneDirections(NetInfo info)
        {
            NetInfo.Direction all = NetInfo.Direction.None;
            if (info.m_lanes != null)
                foreach (NetInfo.Lane lane in info.m_lanes)
                    if ((lane.m_laneType & NetInfo.LaneType.Vehicle) != 0) all |= lane.m_finalDirection;
            return all & NetInfo.Direction.Both;
        }

        /// <summary>Whether a one-way road carries its traffic from its end to its start. The game turns a lane's direction around when the segment is inverted.</summary>
        public static bool RunsBack(NetInfo.Direction lanes, bool inverted)
        {
            return lanes == NetInfo.Direction.Forward ? inverted : lanes == NetInfo.Direction.Backward && !inverted;
        }

        private string MapBuildings(Args a)
        {
            Rect r = a.Area(0);
            return Rows("id | name | x,z | problems", delegate(Action<string> row)
            {
                Building[] all = Singleton<BuildingManager>.instance.m_buildings.m_buffer;
                for (int i = 1; i < all.Length; i++)
                {
                    Building b = all[i];
                    if ((b.m_flags & Building.Flags.Created) != 0 && r.Contains(new Vector2(b.m_position.x, b.m_position.z)))
                        row(i + " | " + session.Catalogue.NameOf(b.Info) + " | " + Text.N(b.m_position.x) + "," + Text.N(b.m_position.z) + " | " + b.m_problems.ToString());
                }
            });
        }

        /// <summary>Everything the game marks with a warning icon. Poles, pipes and roads carry their own, apart from buildings.</summary>
        private string Problems(Args a)
        {
            return Rows("kind id | name | x,z | problems", delegate(Action<string> row)
            {
                Building[] all = Singleton<BuildingManager>.instance.m_buildings.m_buffer;
                for (int i = 1; i < all.Length; i++)
                    if ((all[i].m_flags & Building.Flags.Created) != 0 && all[i].m_problems.IsNotNone)
                        row(Problem("building", i, all[i].Info, all[i].m_position, all[i].m_problems));
                NetManager m = Singleton<NetManager>.instance;
                NetNode[] nodes = m.m_nodes.m_buffer;
                for (int i = 1; i < nodes.Length; i++)
                    if ((nodes[i].m_flags & NetNode.Flags.Created) != 0 && nodes[i].m_problems.IsNotNone)
                        row(Problem("node", i, nodes[i].Info, nodes[i].m_position, nodes[i].m_problems));
                NetSegment[] segments = m.m_segments.m_buffer;
                for (int i = 1; i < segments.Length; i++)
                    if ((segments[i].m_flags & NetSegment.Flags.Created) != 0 && segments[i].m_problems.IsNotNone)
                        row(Problem("segment", i, segments[i].Info, segments[i].m_middlePosition, segments[i].m_problems));
            });
        }

        private string Problem(string kind, int id, PrefabInfo info, Vector3 at, Notification.ProblemStruct problems)
        {
            return kind + " " + id + " | " + session.Catalogue.NameOf(info) + " | " + Text.N(at.x) + "," + Text.N(at.z) + " | " + problems;
        }

        private delegate void Source(Action<string> row);

        /// <summary>Caps the listing but always says how many rows were left out.</summary>
        private static string Rows(string header, Source source)
        {
            StringBuilder t = new StringBuilder(header);
            int n = 0;
            source(delegate(string row) { if (n++ < MaxRows) t.Append("\n" + row); });
            if (n > MaxRows) t.Append("\n(" + (n - MaxRows) + " more not shown; narrow the area or filter)");
            return t.ToString();
        }

        private string Tax(Args a)
        {
            // The economy calls do not check milestones; only the player's own panel does. So the bridge must.
            Catalogue.RequireUnlocked(UnlockManager.Feature.Taxes);
            ItemClass.Service s = a.Choice<ItemClass.Service>(0);
            if (s != ItemClass.Service.Residential && s != ItemClass.Service.Commercial && s != ItemClass.Service.Industrial && s != ItemClass.Service.Office)
                throw new Refusal("tax applies to Residential, Commercial, Industrial or Office");
            int rate = a.Whole(1, 1, 29);
            Singleton<EconomyManager>.instance.SetTaxRate(s, ItemClass.SubService.None, ItemClass.Level.None, rate);
            return s + " tax=" + rate + "%";
        }

        private string Budget(Args a)
        {
            Catalogue.RequireUnlocked(UnlockManager.Feature.Budget);
            ItemClass.Service s = a.Choice<ItemClass.Service>(0);
            if (ItemClass.GetPublicServiceIndex(s) == -1) throw new Refusal(s + " has no budget");
            int percent = a.Whole(1, 50, 150);
            foreach (bool night in new bool[] { false, true })
            {
                Singleton<EconomyManager>.instance.SetBudget(s, ItemClass.SubService.None, percent, night);
                // The player's one slider moves both.
                if (s == ItemClass.Service.FireDepartment) Singleton<EconomyManager>.instance.SetBudget(ItemClass.Service.Disaster, ItemClass.SubService.None, percent, night);
            }
            return s + " budget=" + percent + "%";
        }

        /// <summary>What the player has set for the money of the city: every budget by day and night, every tax.</summary>
        private string Levers(Args a)
        {
            EconomyManager e = Singleton<EconomyManager>.instance;
            StringBuilder t = new StringBuilder("lever | percent, or day/night");
            foreach (ItemClass.Service s in Enum.GetValues(typeof(ItemClass.Service)))
                if (ItemClass.GetPublicServiceIndex(s) != -1) t.Append("\nbudget " + s + " | " + e.GetBudget(s, ItemClass.SubService.None, false) + "/" + e.GetBudget(s, ItemClass.SubService.None, true));
            foreach (ItemClass.SubService s in Enum.GetValues(typeof(ItemClass.SubService)))
                if (ItemClass.GetPublicSubServiceIndex(s) != -1) t.Append("\nbudget " + s + " | " + e.GetBudget(ItemClass.Service.PublicTransport, s, false) + "/" + e.GetBudget(ItemClass.Service.PublicTransport, s, true));
            foreach (ItemClass.SubService s in Enum.GetValues(typeof(ItemClass.SubService)))   // the kind alone decides the rate, so any taxed service will do beside it
                if (ItemClass.GetPrivateSubServiceIndex(s) != -1) t.Append("\ntax " + s + " | " + e.GetTaxRate(ItemClass.Service.Residential, s, ItemClass.Level.None));
            return t.ToString();
        }

        private static readonly UnlockManager.Feature[] Banks = { UnlockManager.Feature.Loans, UnlockManager.Feature.SecondLoan, UnlockManager.Feature.ThirdLoan };

        /// <summary>Each bank makes one offer, as in the player's Loans tab. Offers are in whole currency and percent; running loans are in hundredths.</summary>
        private static EconomyManager.LoanInfo Offer(int bank)
        {
            EconomyManager.LoanInfo[] offers;
            if (!Singleton<EconomyManager>.instance.GetLoanInfo(bank, out offers) || offers.Length == 0) throw new Refusal("that bank has no offer");
            return offers[0];
        }

        private string Loans(Args a)
        {
            StringBuilder t = new StringBuilder("bank | state | amount | interest% | weeks | total to repay");
            for (int i = 0; i < Banks.Length; i++)
            {
                EconomyManager.LoanInfo o = Offer(i);
                EconomyManager.Loan running;
                bool taken = Singleton<EconomyManager>.instance.GetLoan(i, out running) && running.m_length != 0;
                string state = taken ? "running, still owed before interest " + GameTools.Money(running.m_amountLeft)
                    : Singleton<UnlockManager>.instance.Unlocked(Banks[i]) ? "available" : "locked";
                t.Append("\n" + (i + 1) + " | " + state + " | " + o.m_amount + " | " + o.m_interest + " | " + o.m_length + " | " + Text.N(o.m_amount * (1.0 + o.m_interest / 100.0)));
            }
            return t.ToString();
        }

        private string TakeLoan(Args a)
        {
            int bank = a.Whole(0, 1, Banks.Length) - 1;
            Catalogue.RequireUnlocked(Banks[bank]);
            EconomyManager.LoanInfo o = Offer(bank);
            Steps.Finish(Singleton<EconomyManager>.instance.TakeNewLoan(bank, o.m_amount * 100, o.m_interest * 100, o.m_length), "the bank refused; a loan from it may already be running");
            return "borrowed=" + o.m_amount + " to-repay=" + Text.N(o.m_amount * (1.0 + o.m_interest / 100.0)) + " weeks=" + o.m_length;
        }

        private string RepayLoan(Args a)
        {
            int bank = a.Whole(0, 1, Banks.Length) - 1;
            EconomyManager.Loan running;
            if (!Singleton<EconomyManager>.instance.GetLoan(bank, out running) || running.m_length == 0) throw new Refusal("no loan is running at that bank");
            // Asked as the Loans tab asks: the bank would keep a payment that is too small, and the loan with it. The cash that is shown lags behind the real one.
            if (Singleton<EconomyManager>.instance.PeekResource(EconomyManager.Resource.LoanAmount, running.m_amountLeft) != running.m_amountLeft) throw new Refusal("NotEnoughMoney, owed=" + GameTools.Money(running.m_amountLeft));
            Steps.Finish(Singleton<EconomyManager>.instance.PayLoanNow(bank), "the loan was not cleared");
            return "repaid=" + GameTools.Money(running.m_amountLeft);
        }

        private string TimeFlow(Args a)
        {
            int speed = a.Whole(0, 0, 3);
            SimulationManager sim = Singleton<SimulationManager>.instance;
            if (speed > 0) sim.SelectedSimulationSpeed = speed;
            sim.SimulationPaused = speed == 0;
            return speed == 0 ? "paused" : "speed=" + speed;
        }

        private string Look(Args a)
        {
            CameraController c = ToolsModifierControl.cameraController;
            c.ClearTarget();
            Vector3 p = new Vector3(a.Number(0), 0f, a.Number(1));
            p.y = Singleton<TerrainManager>.instance.SampleRawHeightSmooth(p);
            c.m_targetPosition = c.m_currentPosition = p;
            c.m_targetSize = c.m_currentSize = Mathf.Clamp(a.Option("size", 800f), c.m_minDistance, c.m_maxDistance);
            c.m_targetAngle = c.m_currentAngle = new Vector2(a.Option("turn", 0f), Mathf.Clamp(a.Option("tilt", 60f), 0f, 90f));
            return "looking";
        }

        private string Shot(Args a)
        {
            // Unity writes the file after the frame ends; the client waits for it to appear.
            string file = "shot-" + DateTime.Now.ToString("yyyyMMdd-HHmmss-fff") + ".png";
            Application.CaptureScreenshot(Path.Combine(Mailbox.Shots, file));
            return "file=" + file;
        }

        /// <summary>Opens one of the game's info views, or closes it with None. It changes what is shown, never the city.</summary>
        private string Overlay(Args a)
        {
            InfoManager.InfoMode mode = a.Choice<InfoManager.InfoMode>(0);
            InfoManager views = Singleton<InfoManager>.instance;
            if (mode != InfoManager.InfoMode.None && !(views.IsInfoModeAvailable(mode) && Singleton<UnlockManager>.instance.Unlocked(mode))) throw new Refusal(mode + " view is not unlocked yet");
            views.SetCurrentMode(mode, a.Count > 1 ? a.Choice<InfoManager.SubInfoMode>(1) : InfoManager.SubInfoMode.Default);
            return "overlay=" + mode;
        }

        /// <summary>What the player reads in a building's window, including what it needs to improve.</summary>
        private string Inspect(Args a)
        {
            Building[] all = Singleton<BuildingManager>.instance.m_buildings.m_buffer;
            ushort id = a.Id(0, all.Length);
            Building b = all[id];
            if ((b.m_flags & Building.Flags.Created) == 0) throw new Refusal("no such building");
            float progress;
            string need = b.Info.m_buildingAI.GetLevelUpInfo(id, ref all[id], out progress);
            return session.Catalogue.NameOf(b.Info) + " at " + Text.N(b.m_position.x) + "," + Text.N(b.m_position.z) +
                "\nstatus=" + b.Info.m_buildingAI.GetLocalizedStatus(id, ref all[id]) + " problems=" + b.m_problems +
                "\nlevel=" + (b.m_level + 1) + " happiness=" + b.m_happiness + " health=" + b.m_health + " people=" + b.m_citizenCount +
                "\nto improve: " + need;
        }

        private string Milestone(Args a)
        {
            MilestoneInfo next = Singleton<UnlockManager>.instance.GetCurrentMilestone();
            StringBuilder t = new StringBuilder("every milestone is reached");
            if (next != null)
            {
                MilestoneInfo.ProgressInfo p = next.GetLocalizedProgress();
                t = new StringBuilder(p.m_description + " now=" + Text.N(p.m_current) + " needed=" + Text.N(p.m_max));
            }
            UnlockController waits = Singleton<UnlockManager>.instance.m_properties;
            StillLocked(t, typeof(ItemClass.Zone), waits.m_ZoneMilestones);
            StillLocked(t, typeof(UnlockManager.Feature), waits.m_FeatureMilestones);
            return t.ToString();
        }

        private static string WaitsFor(MilestoneInfo m)
        {
            return (object)m == null || Singleton<UnlockManager>.instance.Unlocked(m) ? "" : ": " + m.GetLocalizedProgress().m_description;
        }

        /// <summary>What cannot be used yet, and what the game waits for. Asked from the game, because scenarios and mods change it.</summary>
        private static void StillLocked(StringBuilder t, Type kinds, MilestoneInfo[] waits)
        {
            foreach (object kind in Enum.GetValues(kinds))
            {
                int i = Convert.ToInt32(kind);
                if (i < 0 || waits == null || i >= waits.Length || (object)waits[i] == null || Singleton<UnlockManager>.instance.Unlocked(waits[i])) continue;
                t.Append("\nlocked: " + kind + " | " + waits[i].GetLocalizedProgress().m_description);
            }
        }

        /// <summary>
        /// The window behind the player's milestone button: opened, leafed through and closed. It changes what is shown, never the city.
        /// While any window holds the game it refuses, because closing this one also lets time run again.
        /// </summary>
        private string MilestoneWindow(Args a)
        {
            Leaf leaf = a.Choice<Leaf>(0);
            UIComponent holding = UIView.GetModalComponent();
            if (holding != null) throw new Refusal("a window holds the game (" + holding.name + "); see to that one first");
            UnlockingPanel milestones = ToolsModifierControl.unlockingPanel;
            if (milestones == null) throw new Refusal("the game has no milestone window here");
            if (leaf == Leaf.Open) { milestones.Show(); return "open; it starts where it was last left"; }
            if (!milestones.component.isVisible) throw new Refusal("the milestone window is not open");
            if (leaf == Leaf.Next) milestones.NextMilestone();
            else if (leaf == Leaf.Previous) milestones.PreviousMilestone();
            else { milestones.OnClosed(); return "closed"; }
            return "turned, unless this was the last one; take a shot to read it";
        }

        /// <summary>
        /// Presses the milestone window's own close, which also lets time run again. Only that window: any other one, such as
        /// a save dialog or a bailout offer, asks the player something, so the answer is theirs.
        /// </summary>
        private string CloseMilestone(Args a)
        {
            UIComponent open = UIView.GetModalComponent();
            if (open == null) throw new Refusal("no window is holding the game");
            UnlockingPanel milestones = ToolsModifierControl.unlockingPanel;
            if (milestones == null || open != milestones.component) throw new Refusal("another window is open (" + open.name + "); only the player can answer it");
            milestones.OnClosed();
            return "closed; time runs at normal speed unless the player had paused";
        }

        private string Save(Args a)
        {
            string name, path;
            string failure = Saves.Begin("Claude", out name, out path);
            if (failure != null) throw new Refusal(failure);
            return "saving as '" + name + "'";
        }
    }
}
