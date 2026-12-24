using System;
using System.Collections.Generic;
using System.Reflection;
using ColossalFramework;
using ColossalFramework.Math;
using UnityEngine;

namespace ClaudeBridge
{
    /// <summary>
    /// Who lives and works where, how full each street is, and how well a spot is served, as the game itself counts it. Everything is read
    /// through the kinds and methods that the game asks of every building and road, so it holds for those from the Workshop as well, and for
    /// mods that change how many people a building takes. It judges nothing. Simulation thread.
    /// </summary>
    public class Census
    {
        public const string PeopleHeader = "id | kind | level | x,z | homes lived in/all | children teens young adults seniors | without work | jobs filled/all";
        public const string TrafficHeader = "id | name | x1,z1 | x2,z2 | traffic % | noise";
        private const int MostUnits = 524288;   // the game's own guard against a broken list

        private readonly Catalogue catalogue;
        public Census(Catalogue c) { catalogue = c; }

        public void People(Rect area, Action<string> row)
        {
            Building[] all = Singleton<BuildingManager>.instance.m_buildings.m_buffer;
            for (int i = 1; i < all.Length; i++)
            {
                Building b = all[i];
                if ((b.m_flags & Building.Flags.Completed) == 0 || (b.m_flags & (Building.Flags.Abandoned | Building.Flags.Collapsed)) != 0) continue;
                if (!area.Contains(new Vector2(b.m_position.x, b.m_position.z))) continue;
                int homes = 0, lived = 0, idle = 0, working = 0;
                int[] ages = new int[5];
                Count(b.m_citizenUnits, ref homes, ref lived, ref idle, ref working, ages);
                int jobs = Jobs((ushort)i, b);
                if (homes == 0 && jobs == 0 && working == 0) continue;
                row(i + " | " + b.Info.GetService() + "/" + b.Info.GetSubService() + " | " + (b.m_level + 1) + " | " + Text.N(b.m_position.x) + "," + Text.N(b.m_position.z) +
                    " | " + lived + "/" + homes + " | " + ages[0] + " " + ages[1] + " " + ages[2] + " " + ages[3] + " " + ages[4] + " | " + idle + " | " + working + "/" + jobs);
            }
        }

        private static void Count(uint unit, ref int homes, ref int lived, ref int idle, ref int working, int[] ages)
        {
            CitizenManager m = Singleton<CitizenManager>.instance;
            for (int guard = 0; unit != 0 && guard < MostUnits; guard++)
            {
                CitizenUnit u = m.m_units.m_buffer[unit];
                bool home = (u.m_flags & CitizenUnit.Flags.Home) != 0, work = (u.m_flags & CitizenUnit.Flags.Work) != 0;
                int here = 0;
                for (int k = 0; k < 5 && (home || work); k++)
                {
                    uint id = u.GetCitizen(k);
                    if (id == 0) continue;
                    Citizen c = m.m_citizens.m_buffer[id];
                    if (c.Dead || (c.m_flags & Citizen.Flags.MovingIn) != 0) continue;
                    if (work) { working++; continue; }
                    here++;
                    ages[(int)Citizen.GetAgeGroup(c.Age)]++;
                    if (c.Unemployed != 0) idle++;
                }
                if (home) { homes++; if (here > 0) lived++; }
                unit = u.m_nextUnit;
            }
        }

        /// <summary>How many places to work a building offers. Zoned ones are asked; the city's own declare theirs.</summary>
        private static int Jobs(ushort id, Building b)
        {
            PrivateBuildingAI zoned = b.Info.m_buildingAI as PrivateBuildingAI;
            if (zoned != null)
            {
                int a0, a1, a2, a3;
                zoned.CalculateWorkplaceCount((ItemClass.Level)b.m_level, new Randomizer((int)id), b.Width, b.Length, out a0, out a1, out a2, out a3);
                return a0 + a1 + a2 + a3;
            }
            int sum = 0;
            foreach (FieldInfo f in WorkFields(b.Info.m_buildingAI.GetType())) sum += (int)f.GetValue(b.Info.m_buildingAI);
            return sum;
        }

        private static readonly Dictionary<Type, List<FieldInfo>> known = new Dictionary<Type, List<FieldInfo>>();

        public static List<FieldInfo> WorkFields(Type ai)
        {
            List<FieldInfo> found;
            if (known.TryGetValue(ai, out found)) return found;
            found = new List<FieldInfo>();
            for (int level = 0; level < 4; level++)
            {
                FieldInfo f = ai.GetField("m_workPlaceCount" + level);
                if (f != null && f.FieldType == typeof(int)) found.Add(f);
            }
            known[ai] = found;
            return found;
        }

        /// <summary>The streets that are at least this full, as the game's own Traffic view counts it.</summary>
        public void Traffic(Rect area, int least, Action<string> row)
        {
            NetManager m = Singleton<NetManager>.instance;
            for (int i = 1; i < m.m_segments.m_buffer.Length; i++)
            {
                NetSegment s = m.m_segments.m_buffer[i];
                if ((s.m_flags & NetSegment.Flags.Created) == 0 || s.m_trafficDensity < least || !(s.Info.m_netAI is RoadBaseAI)) continue;
                Vector3 p = m.m_nodes.m_buffer[s.m_startNode].m_position, q = m.m_nodes.m_buffer[s.m_endNode].m_position;
                if (area.Contains(new Vector2(p.x, p.z)) || area.Contains(new Vector2(q.x, q.z)))
                    row(i + " | " + catalogue.NameOf(s.Info) + " | " + Text.N(p.x) + "," + Text.N(p.z) + " | " + Text.N(q.x) + "," + Text.N(q.z) + " | " + Math.Min((int)s.m_trafficDensity, 100) + " | " + s.m_noiseDensity);
            }
        }

        /// <summary>What reaches a spot, such as fire cover, schools, land value or noise. The game spreads it over cells of 38 m; more is more, and the scale differs from kind to kind.</summary>
        public static int Reach(ImmaterialResourceManager.Resource kind, Vector3 p)
        {
            int local;
            Singleton<ImmaterialResourceManager>.instance.CheckLocalResource(kind, p, out local);
            return local;
        }
    }
}
