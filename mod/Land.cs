using System;
using System.Collections.Generic;
using System.Text;
using ColossalFramework;
using ColossalFramework.Math;
using UnityEngine;

namespace ClaudeBridge
{
    /// <summary>What the land offers and how the player divides and plants it: resources, districts, policies and trees.</summary>
    public class Land
    {
        private const int MaxTrees = 400;             // one command stays short enough to stop
        private const float BrushMin = 45f, BrushMax = 200f;
        private readonly ToolController controller = ToolsModifierControl.toolController;
        private readonly Catalogue catalogue;
        private Randomizer random = new Randomizer(Environment.TickCount);

        // The player can hold one specialization of each kind per district; choosing one replaces the other.
        private static readonly DistrictPolicies.Policies[][] Rivals =
        {
            new DistrictPolicies.Policies[] { DistrictPolicies.Policies.Forest, DistrictPolicies.Policies.Farming, DistrictPolicies.Policies.Oil, DistrictPolicies.Policies.Ore },
            new DistrictPolicies.Policies[] { DistrictPolicies.Policies.Leisure, DistrictPolicies.Policies.Tourist, DistrictPolicies.Policies.Organic, DistrictPolicies.Policies.CommercialWallToWall },
            new DistrictPolicies.Policies[] { DistrictPolicies.Policies.Selfsufficient, DistrictPolicies.Policies.ResidentialWallToWall },
            new DistrictPolicies.Policies[] { DistrictPolicies.Policies.Hightech, DistrictPolicies.Policies.OfficeWallToWall, DistrictPolicies.Policies.Financial },
        };

        public enum Resource { Fertility, Forest, Oil, Ore, Pollution, Wind }

        public Land(Catalogue c) { catalogue = c; }

        /// <summary>Resource strength on a grid, north at the top; 0 means none. Wind is the average for the spot, in percent.</summary>
        public string Resources(Resource kind, Rect r, float step) { return Grid(r, step, delegate(Vector3 p) { return Sample(kind, p); }); }

        public delegate int Reading(Vector3 at);

        /// <summary>One number for each spot of a grid, north at the top.</summary>
        public static string Grid(Rect r, float step, Reading read)
        {
            if (step < 20f) throw new Refusal("step must be at least 20");
            int nx = Mathf.FloorToInt(r.width / step) + 1, nz = Mathf.FloorToInt(r.height / step) + 1;
            if (nx * nz > 2500) throw new Refusal((nx * nz) + " samples is too many; use a larger step or a smaller area");
            StringBuilder t = new StringBuilder("columns x from " + Text.N(r.xMin) + " every " + Text.N(step));
            for (int j = nz - 1; j >= 0; j--)
            {
                float z = r.yMin + j * step;
                t.Append("\nz=" + Text.N(z) + ":");
                for (int i = 0; i < nx; i++) t.Append(" " + read(new Vector3(r.xMin + i * step, 0f, z)));
            }
            return t.ToString();
        }

        private static int Sample(Resource kind, Vector3 p)
        {
            if (kind == Resource.Wind)
            {
                p.y = Singleton<TerrainManager>.instance.SampleDetailHeight(p);
                return Mathf.RoundToInt(Singleton<WeatherManager>.instance.SampleWindSpeed(p, true) * 100f);
            }
            NaturalResourceManager.Resource game = (NaturalResourceManager.Resource)Enum.Parse(typeof(NaturalResourceManager.Resource), kind.ToString());
            return Singleton<NaturalResourceManager>.instance.CountResource(game, p, 0f);
        }

        /// <summary>Which way the water near a spot runs, so that people drink upstream of what they drain. It averages the flow,
        /// because single cells swirl along the banks.</summary>
        public string Current(Vector2 at, float reach)
        {
            if (reach < 16f || reach > 1000f) throw new Refusal("reach must be from 16 to 1000");
            TerrainManager terrain = Singleton<TerrainManager>.instance;
            Vector2 sum = Vector2.zero;
            int wet = 0;
            for (float x = -reach; x <= reach; x += 16f)
                for (float z = -reach; z <= reach; z += 16f)
                {
                    if (x * x + z * z > reach * reach) continue;
                    float ground, surface; Vector3 speed, normal;
                    if (!terrain.HasWater(at + new Vector2(x, z)) || !terrain.SampleWaterData(at + new Vector2(x, z), out ground, out surface, out speed, out normal)) continue;
                    wet++;
                    sum += new Vector2(speed.x, speed.z);
                }
            if (wet == 0) throw new Refusal("no water within " + Text.N(reach) + " m of there");
            sum /= wet;
            return Heading(sum) + " speed=" + sum.magnitude.ToString("0.00", System.Globalization.CultureInfo.InvariantCulture) + " samples=" + wet;
        }

        /// <summary>The compass direction something moves in; x is east and y is north.</summary>
        public static string Heading(Vector2 v)
        {
            if (v.magnitude < 0.01f) return "runs nowhere, the water stands still";
            string[] names = { "east", "north-east", "north", "north-west", "west", "south-west", "south", "south-east" };
            return "runs " + names[((int)Math.Round(Math.Atan2(v.y, v.x) / (Math.PI / 4)) + 8) % 8];
        }

        public string Districts()
        {
            DistrictManager m = Singleton<DistrictManager>.instance;
            StringBuilder t = new StringBuilder("id | name | people | policies");
            for (int i = 0; i < m.m_districts.m_buffer.Length; i++)
            {
                if ((m.m_districts.m_buffer[i].m_flags & District.Flags.Created) == 0) continue;
                List<string> on = new List<string>();
                foreach (DistrictPolicies.Policies p in Enum.GetValues(typeof(DistrictPolicies.Policies)))
                    if (p != DistrictPolicies.Policies.None && (i == 0 ? m.IsCityPolicySet(p) : m.IsDistrictPolicySet(p, (byte)i))) on.Add(p.ToString());
                t.Append("\n" + i + " | " + (i == 0 ? "(whole city)" : m.GetDistrictName(i)) + " | " + m.m_districts.m_buffer[i].m_populationData.m_finalCount +
                    " | " + (on.Count == 0 ? "-" : string.Join(", ", on.ToArray())));
            }
            return t.ToString();
        }

        /// <summary>Paints a new district over a rectangle with the game's round brush, so its corners are rounded.</summary>
        public string PaintDistrict(string name, Rect r)
        {
            Catalogue.RequireUnlocked(UnlockManager.Feature.Districts);
            if (Mathf.Min(r.width, r.height) < 2f * BrushMin) throw new Refusal("a district has to be at least " + (2f * BrushMin) + " wide");
            Vector3 centre = new Vector3(r.center.x, 0f, r.center.y);
            if (Singleton<GameAreaManager>.instance.PointOutOfArea(centre)) throw new Refusal("OutOfArea");
            DistrictManager m = Singleton<DistrictManager>.instance;
            byte id;
            if (!m.CreateDistrict(out id)) throw new Refusal("the city already has the most districts it may have");
            bool wide = r.width >= r.height;
            float shortSide = wide ? r.height : r.width, brush = Mathf.Clamp(shortSide / 2f, BrushMin, BrushMax);
            int strokes = Mathf.Max(1, Mathf.CeilToInt((shortSide - 2f * brush) / brush) + 1);
            for (int i = 0; i < strokes; i++)
            {
                float across = strokes == 1 ? shortSide / 2f : Mathf.Lerp(brush, shortSide - brush, i / (float)(strokes - 1));
                Vector3 a = wide ? new Vector3(r.xMin + brush, 0f, r.yMin + across) : new Vector3(r.xMin + across, 0f, r.yMin + brush);
                Vector3 b = wide ? new Vector3(r.xMax - brush, 0f, r.yMin + across) : new Vector3(r.xMin + across, 0f, r.yMax - brush);
                DistrictTool.ApplyBrush(DistrictTool.Layer.Districts, id, brush, a, b, false);
            }
            for (int i = 1; i < m.m_districts.m_buffer.Length; i++)   // one that was painted over whole is gone, as it is with the player's brush
                if (m.m_districts.m_buffer[i].m_flags != 0 && m.m_districts.m_buffer[i].m_totalAlpha == 0) m.ReleaseDistrict((byte)i);
            Steps.Finish(m.SetDistrictName(id, name), "the district was painted but could not be named");
            return "district=" + id;
        }

        /// <summary>The game keeps the group of a policy in its number, 32 to a group.</summary>
        public static bool ForParks(DistrictPolicies.Policies policy) { return (DistrictPolicies.Types)((int)policy >> 5) == DistrictPolicies.Types.Park; }

        public string SetPolicy(int district, DistrictPolicies.Policies policy, bool on)
        {
            Catalogue.RequireUnlocked(UnlockManager.Feature.Policies);
            DistrictManager m = Singleton<DistrictManager>.instance;
            if (policy == DistrictPolicies.Policies.None || !m.IsPolicyLoaded(policy)) throw new Refusal(policy + " is not part of this game");
            if (!Singleton<UnlockManager>.instance.Unlocked(policy)) throw new Refusal(policy + " is not unlocked yet");
            if ((m.m_districts.m_buffer[district].m_flags & District.Flags.Created) == 0) throw new Refusal("no such district");
            if (ForParks(policy)) throw new Refusal(policy + " is a policy for park areas, and a district or the city takes no notice of it");
            DistrictPolicies.Policies[] rivals = Array.Find(Rivals, delegate(DistrictPolicies.Policies[] g) { return Array.IndexOf(g, policy) >= 0; });
            if (district == 0)
            {
                if (rivals != null) throw new Refusal("a specialization needs a district; paint one first");
                if (on) m.SetCityPolicy(policy); else m.UnsetCityPolicy(policy);
            }
            else
            {
                if (on && rivals != null)
                    foreach (DistrictPolicies.Policies other in rivals) if (other != policy) m.UnsetDistrictPolicy(other, (byte)district);
                if (on) m.SetDistrictPolicy(policy, (byte)district); else m.UnsetDistrictPolicy(policy, (byte)district);
            }
            return policy + "=" + (on ? "on" : "off");
        }

        /// <summary>Plants trees scattered over a rectangle. Spots the player could not plant on are skipped and counted.</summary>
        public string Plant(TreeInfo prefab, Rect r, float spacing)
        {
            Catalogue.RequireUnlocked(UnlockManager.Feature.Landscaping);
            if (spacing < 4f) throw new Refusal("spacing must be at least 4");
            int nx = Mathf.FloorToInt(r.width / spacing) + 1, nz = Mathf.FloorToInt(r.height / spacing) + 1;
            if (nx * nz > MaxTrees) throw new Refusal((nx * nz) + " trees is more than " + MaxTrees + "; use a wider spacing or a smaller area");
            TreeManager trees = Singleton<TreeManager>.instance;
            EconomyManager bank = Singleton<EconomyManager>.instance;
            int planted = 0, skipped = 0, spent = 0;
            ulong[] segments, buildings;
            controller.BeginColliding(out segments, out buildings);
            try
            {
                for (int j = 0; j < nz; j++)
                    for (int i = 0; i < nx; i++)
                    {
                        Vector3 p = new Vector3(r.xMin + i * spacing + Jitter(r.width, spacing), 0f, r.yMin + j * spacing + Jitter(r.height, spacing));
                        p.y = Singleton<TerrainManager>.instance.SampleDetailHeight(p);
                        TreeInfo tree = prefab.GetVariation(ref random);
                        if (TreeTool.CheckPlacementErrors(tree, p, false, trees.m_trees.NextFreeItem(ref random), segments, buildings) != ToolBase.ToolErrors.None) { skipped++; continue; }
                        if (!trees.CheckLimits()) throw new Refusal("TooManyObjects after " + planted + " trees");
                        int cost = tree.GetConstructionCost();
                        if (bank.PeekResource(EconomyManager.Resource.Construction, cost) != cost) throw new Refusal("NotEnoughMoney after " + planted + " trees");
                        uint id;
                        if (!trees.CreateTree(out id, ref random, tree, p, true)) throw new Refusal("the game refused after " + planted + " trees");
                        bank.FetchResource(EconomyManager.Resource.Construction, cost, tree.m_class);   // paid only once the tree stands
                        planted++; spent += cost;
                    }
            }
            finally { controller.EndColliding(); }
            return "planted=" + planted + " skipped=" + skipped + " cost=" + GameTools.Money(spent);
        }

        // Rows of trees look planted by a machine. A single line (no width) stays a line.
        private float Jitter(float side, float spacing) { return side < 1f ? 0f : (random.Int32(1000u) / 1000f - 0.5f) * spacing * 0.8f; }
    }

    public static class Steps
    {
        /// <summary>Runs a game action that reports success through its last step.</summary>
        public static void Finish(IEnumerator<bool> action, string otherwise)
        {
            bool done = false;
            while (action.MoveNext()) done = action.Current;
            if (!done) throw new Refusal(otherwise);
        }
    }
}
