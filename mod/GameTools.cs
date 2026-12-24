using System;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using ColossalFramework;
using ColossalFramework.Math;
using UnityEngine;

namespace ClaudeBridge
{
    public static class Bits
    {
        /// <summary>The positions of the bits that are set, in a mask kept as 64-bit words.</summary>
        public static IEnumerable<int> Set(ulong[] mask)
        {
            for (int word = 0; word < mask.Length; word++)
                if (mask[word] != 0)
                    for (int bit = 0; bit < 64; bit++)
                        if ((mask[word] & (1UL << bit)) != 0) yield return (word << 6) | bit;
        }
    }

    /// <summary>Private members of the game that the bridge relies on, resolved together so a game update fails at load.</summary>
    public static class Internals
    {
        private const BindingFlags Any = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
        public static readonly FieldInfo Ray = Field("m_mouseRay"), RayLength = Field("m_mouseRayLength"),
            RayValid = Field("m_mouseRayValid"), Errors = Field("m_placementErrors"), Cost = Field("m_constructionCost"),
            Position = Field("m_mousePosition"), Elevation = Field("m_elevation"), Rate = Field("m_productionRate");
        public static readonly MethodInfo Construct = typeof(BuildingTool).GetMethod("CreateBuilding", Any, null, Type.EmptyTypes, null);
        public static readonly MethodInfo Demolish = typeof(BulldozeTool).GetMethod("TryDeleteBuilding", Any, null, new Type[] { typeof(ushort) }, null);

        /// <summary>Where a stop would be: which side of the street, which platform.</summary>
        public static readonly MethodInfo StopPosition = typeof(TransportTool).GetMethod("GetStopPosition", Any);

        /// <summary>One bit per building: those the last tested road or building overlaps. The game removes them when it builds.</summary>
        public static readonly FieldInfo Overlapped = typeof(ToolController).GetField("m_collidingBuildings2", Any);

        private static FieldInfo Field(string name) { return typeof(BuildingTool).GetField(name, Any); }

        public static string Missing()
        {
            List<string> gone = new List<string>();
            foreach (FieldInfo f in typeof(Internals).GetFields(BindingFlags.Static | BindingFlags.Public))
                if (f.GetValue(null) == null) gone.Add(f.Name);
            return string.Join(", ", gone.ToArray());
        }
    }

    /// <summary>What can be built, by name. Unity object names are readable only on the main thread, so they are copied once.</summary>
    public class Catalogue
    {
        public readonly SortedDictionary<string, NetInfo> Networks = new SortedDictionary<string, NetInfo>(StringComparer.OrdinalIgnoreCase);
        public readonly SortedDictionary<string, BuildingInfo> Buildings = new SortedDictionary<string, BuildingInfo>(StringComparer.OrdinalIgnoreCase);
        public readonly SortedDictionary<string, TreeInfo> Trees = new SortedDictionary<string, TreeInfo>(StringComparer.OrdinalIgnoreCase);
        /// <summary>The kinds of line that a player can draw, by the two rules of the game's build menu. Several kinds can share one type: city buses and the coaches between cities are both "Bus", and no city depot serves a coach.</summary>
        public readonly List<TransportInfo> Lines = new List<TransportInfo>();
        private readonly Dictionary<PrefabInfo, string> names = new Dictionary<PrefabInfo, string>();

        private readonly Dictionary<PrefabInfo, bool> forms = new Dictionary<PrefabInfo, bool>();

        /// <summary>Whether a network is the bridge, elevated, slope, tunnel or connected form of another one. The road tool picks those itself.</summary>
        public bool IsForm(PrefabInfo p) { return forms.ContainsKey(p); }

        /// <summary>Where a road keeps its other forms. The game links them there for every road, also for one from the Workshop, whatever it is called.</summary>
        public static List<FieldInfo> FormFields(Type ai)
        {
            List<FieldInfo> found = new List<FieldInfo>();
            foreach (FieldInfo f in ai.GetFields(BindingFlags.Instance | BindingFlags.Public))
                if (f.FieldType == typeof(NetInfo) && f.DeclaringType != typeof(NetAI)) found.Add(f);   // the base class holds the way back to the road itself
            return found;
        }

        private void NoteForms(NetInfo n)
        {
            if ((object)n.m_netAI == null) return;
            foreach (FieldInfo f in FormFields(n.m_netAI.GetType()))
            {
                NetInfo form = f.GetValue(n.m_netAI) as NetInfo;
                if ((object)form != null && (object)form != (object)n) forms[form] = true;
            }
        }

        public Catalogue()
        {
            for (uint i = 0; i < PrefabCollection<NetInfo>.LoadedCount(); i++)
            {
                NetInfo n = PrefabCollection<NetInfo>.GetLoaded(i);
                if (n == null) continue;
                names[n] = n.name;
                NoteForms(n);
                if ((n.m_availableIn & ItemClass.Availability.Game) != 0) Networks[n.name] = n;
            }
            for (uint i = 0; i < PrefabCollection<BuildingInfo>.LoadedCount(); i++)
            {
                BuildingInfo b = PrefabCollection<BuildingInfo>.GetLoaded(i);
                if (b == null) continue;
                names[b] = b.name;
                // Zoned buildings grow by themselves; the player cannot place them, so neither can the bridge.
                if ((b.m_availableIn & ItemClass.Availability.Game) != 0 && b.m_placementStyle == ItemClass.Placement.Manual) Buildings[b.name] = b;
            }
            for (uint i = 0; i < PrefabCollection<TreeInfo>.LoadedCount(); i++)
            {
                TreeInfo t = PrefabCollection<TreeInfo>.GetLoaded(i);
                if (t == null) continue;
                names[t] = t.name;
                if ((t.m_availableIn & ItemClass.Availability.Game) != 0) Trees[t.name] = t;
            }
            for (uint i = 0; i < PrefabCollection<TransportInfo>.LoadedCount(); i++)
            {
                TransportInfo l = PrefabCollection<TransportInfo>.GetLoaded(i);
                if (l == null) continue;
                names[l] = l.name;
                if ((l.m_pathVisibility & ItemClass.Availability.Game) != 0 && l.m_placementStyle == ItemClass.Placement.Manual) Lines.Add(l);
            }
        }

        public static void RequireUnlocked(UnlockManager.Feature feature)
        {
            if (!Singleton<UnlockManager>.instance.Unlocked(feature)) throw new Refusal(feature + " is not unlocked yet; it comes with a population milestone");
        }

        public string NameOf(PrefabInfo p)
        {
            string n;
            return (object)p != null && names.TryGetValue(p, out n) ? n : "?";
        }

        public static T Find<T>(SortedDictionary<string, T> from, string name) where T : PrefabInfo
        {
            T found;
            if (!from.TryGetValue(name, out found)) throw new Refusal("nothing buildable is called '" + name + "'");
            if (!Unlocked(found)) throw new Refusal("'" + name + "' is not unlocked in this city yet");
            return found;
        }

        /// <summary>Some content-pack buildings carry no milestone of their own; the player still cannot reach them until their service opens.</summary>
        public static bool Unlocked(PrefabInfo p)
        {
            UnlockManager m = Singleton<UnlockManager>.instance;
            return m.Unlocked(p.GetUnlockMilestone()) && m.Unlocked(p.GetService());
        }
    }

    /// <summary>
    /// Builds by operating the game's own tools, so snapping, collisions, slope, ownership and price
    /// are decided by the same code as for a player. (ICities' CreateBuilding skips all of them.)
    /// Everything here runs on the simulation thread.
    /// </summary>
    public class GameTools
    {
        private const float SkyHeight = 1100f, RayReach = 1300f;   // terrain tops out at 1024 m
        private const float CellsPerBlockReach = 46f;              // the game's own margin when scanning zone blocks
        private readonly Catalogue catalogue;
        private readonly BuildingTool builder;
        private readonly BulldozeTool bulldozer;
        private readonly ToolController controller;
        private readonly FastList<NetTool.NodePosition> nodes = new FastList<NetTool.NodePosition>();

        public GameTools(Catalogue catalogue)
        {
            this.catalogue = catalogue;
            string missing = Internals.Missing();
            if (missing != "") throw new InvalidOperationException("this game version lacks: " + missing);
            builder = ToolsModifierControl.GetTool<BuildingTool>();
            bulldozer = ToolsModifierControl.GetTool<BulldozeTool>();
            controller = ToolsModifierControl.toolController;
            if (builder == null || bulldozer == null || controller == null) throw new InvalidOperationException("the game's build tools were not found");
        }

        private static Ray Down(float x, float z) { return new Ray(new Vector3(x, SkyHeight, z), Vector3.down); }

        private static void Check(ToolBase.ToolErrors e)
        {
            if (e != ToolBase.ToolErrors.None) throw new Refusal(e.ToString());
        }

        /// <summary>
        /// The game replaces homes, shops and workplaces without a word when a road or public building is put on them.
        /// Here that takes an explicit wish. Call it right after the game's own test, which leaves the list behind.
        /// </summary>
        private string Replacing(bool agreed)
        {
            ulong[] overlapped = (ulong[])Internals.Overlapped.GetValue(controller);
            Building[] all = Singleton<BuildingManager>.instance.m_buildings.m_buffer;
            List<string> gone = new List<string>();
            foreach (int id in Bits.Set(overlapped))
                if ((all[id].m_flags & Building.Flags.Created) != 0) gone.Add(catalogue.NameOf(all[id].Info) + " at " + At(all[id].m_position));
            if (gone.Count == 0) return "";
            string what = gone.Count + " building(s): " + string.Join("; ", gone.ToArray());
            if (!agreed) throw new Refusal("this would replace " + what + ". Choose another spot, or ask the player and add replace=yes");
            return " replaces " + what;
        }

        private static NetTool.ControlPoint PointAt(NetInfo info, float x, float z, float elevation, bool snap)
        {
            NetTool.ControlPoint p;
            NetNode.Flags skipNodes = snap ? NetNode.Flags.ForbidLaneConnection : NetNode.Flags.All;
            NetSegment.Flags skipSegments = snap ? NetSegment.Flags.Untouchable : NetSegment.Flags.All;
            Building.Flags skipBuildings = info.m_snapBuildingNodes ? Building.Flags.Untouchable : Building.Flags.All;
            if (!NetTool.MakeControlPoint(Down(x, z), RayReach, info, false, skipNodes, skipSegments, skipBuildings, elevation, elevation < 0f, out p))
                throw new Refusal("no ground at " + x + "," + z);
            return p;
        }

        /// <summary>What the game shows as the cost a week, at a budget of 100%. It counts in its own small unit.</summary>
        public static string Weekly(int upkeep) { return (upkeep * 0.0016f).ToString("0.##", System.Globalization.CultureInfo.InvariantCulture); }

        /// <summary>Upkeep goes by length and by form: a bridge costs more to keep than the same road on the ground. A curve's length is taken between its chord and its corner.</summary>
        private static int Upkeep(NetInfo info, NetTool.ControlPoint start, NetTool.ControlPoint middle, NetTool.ControlPoint end)
        {
            float chord = VectorUtils.LengthXZ(end.m_position - start.m_position);
            float corner = VectorUtils.LengthXZ(middle.m_position - start.m_position) + VectorUtils.LengthXZ(end.m_position - middle.m_position);
            float length = (chord + corner) / 2f;
            ToolBase.ToolErrors ignored = ToolBase.ToolErrors.None;
            NetInfo form = info.m_netAI.GetInfo(Mathf.Min(start.m_elevation, end.m_elevation), Mathf.Max(start.m_elevation, end.m_elevation), length, false, false, corner > chord + 1f, false, ref ignored);
            return (form ?? info).m_netAI.GetMaintenanceCost(start.m_position, start.m_position + VectorUtils.NormalizeXZ(end.m_position - start.m_position) * length);
        }

        /// <summary>A road, pipe, power line or track. 'bend' is the corner control point of a curve, or null when straight.</summary>
        public string Network(NetInfo info, Vector2 from, Vector2 to, Vector2? bend, float fromHeight, float toHeight, bool replace, bool test)
        {
            NetTool.ControlPoint start = PointAt(info, from.x, from.y, fromHeight, true);
            NetTool.ControlPoint end = PointAt(info, to.x, to.y, toHeight, true);
            NetTool.ControlPoint middle;
            if (bend.HasValue) middle = PointAt(info, bend.Value.x, bend.Value.y, (fromHeight + toHeight) / 2f, false);
            else
            {
                middle = end;
                middle.m_position = (start.m_position + end.m_position) * 0.5f;
                middle.m_elevation = (start.m_elevation + end.m_elevation) * 0.5f;
            }
            middle.m_node = 0;
            middle.m_segment = 0;
            middle.m_direction = VectorUtils.NormalizeXZ(middle.m_position - start.m_position);
            end.m_direction = VectorUtils.NormalizeXZ(end.m_position - middle.m_position);

            ushort node, segment; int cost, rate;
            Check(NetTool.CreateNode(info, start, middle, end, nodes, 1000, true, false, true, true, false, false, 0, out node, out segment, out cost, out rate));
            string what = "cost=" + Money(cost) + " upkeep=" + Weekly(Upkeep(info, start, middle, end)) + " from=" + At(start.m_position) + " to=" + At(end.m_position) + Replacing(replace);
            if (test) return what;
            int ignored;
            Check(NetTool.CreateNode(info, start, middle, end, nodes, 1000, false, false, true, true, false, false, 0, out node, out segment, out ignored, out rate));
            if (info.m_class.m_service == ItemClass.Service.Road)
                Singleton<CoverageManager>.instance.CoverageUpdated(ItemClass.Service.None, ItemClass.SubService.None, ItemClass.Level.None);
            return what + " segment=" + segment;
        }

        /// <summary>Aims the player's building tool straight down at a point and reads its verdict. Roadside buildings snap and turn to the road.</summary>
        public string Place(BuildingInfo info, float x, float z, float degrees, bool replace, bool test)
        {
            if ((object)controller.CurrentTool == (object)builder) throw new Refusal("the player is holding the building tool; it has to be put down first");
            if (!info.CanBeBuilt()) throw new Refusal("the city already has the most it may have of these");
            BuildingInfo prefab = builder.m_prefab; float angle = builder.m_angle; int relocate = builder.m_relocate;
            object height = Internals.Elevation.GetValue(builder), valid = Internals.RayValid.GetValue(builder);
            try
            {
                builder.m_prefab = info;
                builder.m_angle = degrees;
                builder.m_relocate = 0;
                Internals.Elevation.SetValue(builder, 0);
                Internals.Ray.SetValue(builder, Down(x, z));
                Internals.RayLength.SetValue(builder, RayReach);
                Internals.RayValid.SetValue(builder, true);
                builder.SimulationStep();
                Check((ToolBase.ToolErrors)Internals.Errors.GetValue(builder));
                string what = "cost=" + Money((int)Internals.Cost.GetValue(builder)) + " upkeep=" + Weekly(info.GetMaintenanceCost()) + " at=" + At((Vector3)Internals.Position.GetValue(builder));
                string promise = info.m_buildingAI.GetConstructionInfo((int)Internals.Rate.GetValue(builder));   // e.g. a turbine's output here
                if (!string.IsNullOrEmpty(promise)) what += " (" + promise.Replace('\n', ' ') + ")";
                what += Replacing(replace);
                if (test) return what;
                Finish((IEnumerator)Internals.Construct.Invoke(builder, null));
                return what;
            }
            finally
            {
                builder.m_prefab = prefab; builder.m_angle = angle; builder.m_relocate = relocate;
                Internals.Elevation.SetValue(builder, height);
                Internals.RayValid.SetValue(builder, valid);
                Internals.Errors.SetValue(builder, ToolBase.ToolErrors.Pending);
            }
        }

        /// <summary>Zones the free cells whose centres fall in a rectangle. Like the player's brush, it does not repaint zoned cells.</summary>
        public string Zone(ItemClass.Zone zone, Rect area)
        {
            if (zone != ItemClass.Zone.Unzoned && !Singleton<UnlockManager>.instance.Unlocked(zone)) throw new Refusal(zone + " zoning is not unlocked yet");
            ZoneManager zones = Singleton<ZoneManager>.instance;
            int changed = 0, usable = 0;
            for (int id = 1; id < zones.m_blocks.m_buffer.Length; id++)
            {
                ZoneBlock b = zones.m_blocks.m_buffer[id];
                if ((b.m_flags & ZoneBlock.FLAG_CREATED) == 0 || (b.m_flags & ZoneBlock.FLAG_DELETED) != 0) continue;
                if (b.m_position.x < area.xMin - CellsPerBlockReach || b.m_position.x > area.xMax + CellsPerBlockReach ||
                    b.m_position.z < area.yMin - CellsPerBlockReach || b.m_position.z > area.yMax + CellsPerBlockReach) continue;
                Vector2 across = new Vector2(Mathf.Cos(b.m_angle), Mathf.Sin(b.m_angle)) * 8f, along = new Vector2(across.y, -across.x);
                bool dirty = false;
                for (int row = 0; row < b.RowCount; row++)
                    for (int col = 0; col < ZoneBlock.COLUMN_COUNT; col++)
                    {
                        if ((b.m_valid & (1UL << ((row << 3) | col))) == 0) continue;
                        if (!area.Contains(VectorUtils.XZ(b.m_position) + (col - 3.5f) * across + (row - 3.5f) * along)) continue;
                        usable++;
                        if (zone != ItemClass.Zone.Unzoned && b.GetZone(col, row) != ItemClass.Zone.Unzoned) continue;
                        if (zones.m_blocks.m_buffer[id].SetZone(col, row, zone)) { changed++; dirty = true; }
                    }
                if (dirty) zones.m_blocks.m_buffer[id].RefreshZoning((ushort)id);
            }
            if (usable == 0) throw new Refusal("no zonable cells there; zoning needs a road alongside");
            return "changed=" + changed + " usable=" + usable;
        }

        private const float Square = 80f;

        /// <summary>
        /// How many cells of each zone lie in each square of 80 m. A square belongs to the area that holds its middle, so that a
        /// city read in parts counts each square once.
        /// </summary>
        public void Zoned(Rect area, Action<string> row)
        {
            ZoneManager zones = Singleton<ZoneManager>.instance;
            SortedDictionary<string, int> cells = new SortedDictionary<string, int>(StringComparer.Ordinal);
            for (int id = 1; id < zones.m_blocks.m_buffer.Length; id++)
            {
                ZoneBlock b = zones.m_blocks.m_buffer[id];
                if ((b.m_flags & ZoneBlock.FLAG_CREATED) == 0 || (b.m_flags & ZoneBlock.FLAG_DELETED) != 0) continue;
                Vector2 across = new Vector2(Mathf.Cos(b.m_angle), Mathf.Sin(b.m_angle)) * 8f, along = new Vector2(across.y, -across.x);
                for (int r = 0; r < b.RowCount; r++)
                    for (int c = 0; c < ZoneBlock.COLUMN_COUNT; c++)
                    {
                        ItemClass.Zone zone = b.GetZone(c, r);
                        if ((b.m_valid & (1UL << ((r << 3) | c))) == 0 || zone == ItemClass.Zone.Unzoned) continue;
                        Vector2 at = VectorUtils.XZ(b.m_position) + (c - 3.5f) * across + (r - 3.5f) * along;
                        int x = Mathf.FloorToInt(at.x / Square), z = Mathf.FloorToInt(at.y / Square);
                        if (!area.Contains(new Vector2((x + 0.5f) * Square, (z + 0.5f) * Square))) continue;
                        string key = (z + 500) * 1000 + x + 500 + " | " + Text.N((x + 0.5f) * Square) + "," + Text.N((z + 0.5f) * Square) + " | " + zone;
                        int n;
                        cells.TryGetValue(key, out n);
                        cells[key] = n + 1;
                    }
            }
            foreach (KeyValuePair<string, int> k in cells) row(k.Key + " | " + k.Value);
        }

        /// <summary>Changes one stretch of road, pipe or line to another type of the same service, as the player's upgrade tool does.</summary>
        public string Upgrade(ushort id, NetInfo to, bool replace)
        {
            NetManager m = Singleton<NetManager>.instance;
            NetSegment s = m.m_segments.m_buffer[id];
            if ((s.m_flags & NetSegment.Flags.Created) == 0) throw new Refusal("no such segment");
            if ((s.m_flags & (NetSegment.Flags.Untouchable | NetSegment.Flags.Collapsed)) != 0) throw new Refusal("that segment cannot be upgraded");
            if (s.Info.m_class.m_service != to.m_class.m_service || s.Info.m_class.m_subService != to.m_class.m_subService) throw new Refusal("that is a different kind of network");
            if (!s.Info.m_netAI.CanUpgradeTo(to)) throw new Refusal("CannotUpgrade");
            NetTool.ControlPoint start = EndOf(s.m_startNode, s.m_startDirection), end = EndOf(s.m_endNode, -s.m_endDirection);
            NetTool.ControlPoint middle = new NetTool.ControlPoint();
            middle.m_segment = id;
            middle.m_position = start.m_position + start.m_direction * (to.GetMinNodeDistance() + 1f);
            middle.m_direction = start.m_direction;
            middle.m_elevation = Mathf.Lerp(start.m_elevation, end.m_elevation, 0.5f);
            ushort node, segment; int cost, rate;
            Check(NetTool.CreateNode(to, start, middle, end, nodes, 1000, true, false, true, true, false, false, 0, out node, out segment, out cost, out rate));
            string what = "cost=" + Money(cost) + Replacing(replace);
            Check(NetTool.CreateNode(to, start, middle, end, nodes, 1000, false, false, true, true, false, false, 0, out node, out segment, out cost, out rate));
            return what + " segment=" + segment;
        }

        private static NetTool.ControlPoint EndOf(ushort node, Vector3 direction)
        {
            NetNode n = Singleton<NetManager>.instance.m_nodes.m_buffer[node];
            NetTool.ControlPoint p = new NetTool.ControlPoint();
            p.m_node = node;
            p.m_position = n.m_position;
            p.m_direction = direction;
            p.m_elevation = n.Info.m_netAI.IsUnderground() ? -(float)n.m_elevation : n.m_elevation;
            p.m_outside = (n.m_flags & NetNode.Flags.Outside) != 0;
            return p;
        }

        public string RemoveSegment(ushort id)
        {
            NetSegment s = Singleton<NetManager>.instance.m_segments.m_buffer[id];
            if ((s.m_flags & NetSegment.Flags.Created) == 0) throw new Refusal("no such segment");
            if ((s.m_flags & NetSegment.Flags.Untouchable) != 0) throw new Refusal("that segment belongs to a building");
            Finish(bulldozer.DeleteSegment(id, DefaultTool.FindSecondarySegment(id)));
            return "removed";
        }

        public string RemoveBuilding(ushort id)
        {
            Building[] all = Singleton<BuildingManager>.instance.m_buildings.m_buffer;
            if ((all[id].m_flags & Building.Flags.Created) == 0) throw new Refusal("no such building");
            if ((all[id].m_flags & Building.Flags.Untouchable) != 0) throw new Refusal("that is part of another building");
            Check(all[id].Info.m_buildingAI.CheckBulldozing(id, ref all[id]));
            Finish((IEnumerator)Internals.Demolish.Invoke(bulldozer, new object[] { id }));
            return (all[id].m_flags & Building.Flags.Created) == 0 ? "removed" : "not removed yet; the game is asking the player to confirm";
        }

        public string BuyTile(int x, int z)
        {
            GameAreaManager areas = Singleton<GameAreaManager>.instance;
            if (!areas.CanUnlock(x, z)) throw new Refusal("that tile cannot be bought now (already owned, not adjacent, or no purchase available)");
            int index = areas.GetTileIndex(x, z), price = areas.CalculateTilePrice(index);
            EconomyManager bank = Singleton<EconomyManager>.instance;
            if (bank.PeekResource(EconomyManager.Resource.LandPrice, price) != price) throw new Refusal("NotEnoughMoney, price=" + Money(price));
            // Money is taken only once the land is really ours.
            if (!areas.UnlockArea(index)) throw new Refusal("the game refused the purchase");
            bank.FetchResource(EconomyManager.Resource.LandPrice, price, ItemClass.Service.None, ItemClass.SubService.None, ItemClass.Level.Level1);
            return "price=" + Money(price);
        }

        private static void Finish(IEnumerator steps) { while (steps.MoveNext()) { } }
        public static string Money(long cents) { return Text.N(cents / 100); }
        private static string At(Vector3 p) { return Text.N(p.x) + "," + Text.N(p.z) + " height=" + Text.N(p.y); }
    }
}
