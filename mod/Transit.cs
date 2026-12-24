using System;
using System.Collections.Generic;
using System.Text;
using ColossalFramework;
using UnityEngine;

namespace ClaudeBridge
{
    /// <summary>
    /// Transport lines, drawn by the rules of the game's own line tool: it decides where a stop may be, on which side of the street, and at which platform.
    /// Vehicles then find their way by themselves, which takes a while; 'lines' tells whether they did. Everything here runs on the simulation thread.
    /// </summary>
    public class Transit
    {
        private const float StreetReach = 40f, StationReach = 200f;
        private readonly Catalogue catalogue;
        private readonly TransportTool tool;
        private readonly ToolController controller;

        public Transit(Catalogue catalogue)
        {
            this.catalogue = catalogue;
            tool = ToolsModifierControl.GetTool<TransportTool>();
            controller = ToolsModifierControl.toolController;
        }

        private struct Stop { public Vector3 At; public bool Fixed; }

        private TransportInfo Kind(TransportInfo.TransportType type)
        {
            List<TransportInfo> kinds = catalogue.Lines.FindAll(delegate(TransportInfo k) { return k.m_transportType == type; });
            if (kinds.Count > 1)
            {
                List<TransportInfo> served = kinds.FindAll(Served);
                if (served.Count > 0) kinds = served;
            }
            if (kinds.Count == 0) throw new Refusal("this game has no " + type + " lines that a player can draw");
            if (kinds.Count > 1) throw new Refusal("this game has several kinds of " + type + " lines, and no building here tells which one is meant: " + string.Join(", ", kinds.ConvertAll<string>(delegate(TransportInfo k) { return catalogue.NameOf(k); }).ToArray()));
            TransportInfo info = kinds[0];
            if (!Catalogue.Unlocked(info)) throw new Refusal(type + " lines are not unlocked in this city yet");
            return info;
        }

        /// <summary>Whether a building that stands in the city sends vehicles of exactly this kind.</summary>
        private static bool Served(TransportInfo info)
        {
            Building[] all = Singleton<BuildingManager>.instance.m_buildings.m_buffer;
            for (int i = 1; i < all.Length; i++)
            {
                if ((all[i].m_flags & (Building.Flags.Created | Building.Flags.Deleted)) != Building.Flags.Created || (object)all[i].Info == null) continue;
                DepotAI depot = all[i].Info.m_buildingAI as DepotAI;
                if ((object)depot != null && ((object)depot.m_transportInfo == (object)info || (object)depot.m_secondaryTransportInfo == (object)info)) return true;
            }
            return false;
        }

        /// <summary>A line that calls at every point in turn and then begins again. All stops are found before the first one is made.</summary>
        public string Line(TransportInfo.TransportType type, Vector2[] points, bool test)
        {
            if (points.Length < 2) throw new Refusal("a line needs at least two stops");
            if (tool == null || Internals.StopPosition == null) throw new Refusal("the game's line tool was not found");
            if ((object)controller.CurrentTool == (object)tool) throw new Refusal("the player is drawing a line; that has to be finished first");
            TransportInfo info = Kind(type);
            List<Stop> stops = new List<Stop>();
            for (int i = 0; i < points.Length; i++)
            {
                Stop stop = Find(info, points[i], i + 1);
                for (int j = 0; j < stops.Count; j++)
                    if (Vector3.SqrMagnitude(stops[j].At - stop.At) < 6.25f) throw new Refusal("stops " + (j + 1) + " and " + (i + 1) + " come to the same place; put one on the other side of the street");
                stops.Add(stop);
            }
            StringBuilder where = new StringBuilder("kind=" + catalogue.NameOf(info) + " stops at");
            foreach (Stop s in stops) where.Append(" " + Text.N(s.At.x) + "," + Text.N(s.At.z));
            string cost = " upkeep=" + GameTools.Weekly(info.m_maintenanceCostPerVehicle * 100) + " a vehicle" + (Served(info) ? "" : "\nNOTE: no building here sends vehicles of this kind, so nobody would be picked up. Build its depot or station first.");
            if (test) return where + cost;

            TransportManager lines = Singleton<TransportManager>.instance;
            ushort id;
            if (!lines.CreateLine(out id, ref Singleton<SimulationManager>.instance.m_randomizer, info, true)) throw new Refusal("the city has as many lines as the game allows");
            bool ok = true;
            foreach (Stop s in stops) ok = ok && lines.m_lines.m_buffer[id].AddStop(id, -1, s.At, s.Fixed);
            ok = ok && lines.m_lines.m_buffer[id].AddStop(id, -1, stops[0].At, stops[0].Fixed);   // back at the first stop, the line is complete
            if (!ok || !lines.m_lines.m_buffer[id].Complete)
            {
                lines.ReleaseLine(id);
                throw new Refusal("the game did not accept the line, and nothing of it is left");
            }
            return "line=" + id + " " + where + cost;
        }

        public string Remove(int id)
        {
            TransportManager lines = Singleton<TransportManager>.instance;
            if (!Shown(lines.m_lines.m_buffer[id])) throw new Refusal("no such line");
            lines.ReleaseLine((ushort)id);
            return "removed";
        }

        private static bool Shown(TransportLine l) { return (l.m_flags & TransportLine.Flags.Created) != 0 && (l.m_flags & TransportLine.Flags.Temporary) == 0; }   // a line that the player only hid from the map still runs

        public string Lines()
        {
            TransportManager lines = Singleton<TransportManager>.instance;
            StringBuilder t = new StringBuilder("id | kind | number | stops | vehicles | riders a week | waiting | length | state");
            for (int id = 1; id < lines.m_lines.m_buffer.Length; id++)
            {
                TransportLine l = lines.m_lines.m_buffer[id];
                if (!Shown(l) || (object)l.Info == null) continue;
                int waiting = 0, count = 0;
                bool searching = false, failed = false;
                ushort stop = l.m_stops;
                while (stop != 0 && count < 32768)
                {
                    waiting += l.CalculatePassengerCount(stop);
                    count++;
                    ushort segment = TransportLine.GetNextSegment(stop);
                    if (segment != 0)
                    {
                        NetSegment.Flags f = Singleton<NetManager>.instance.m_segments.m_buffer[segment].m_flags;
                        searching |= (f & NetSegment.Flags.PathLength) == 0;   // the game looks for every way again from time to time, so waiting for a path alone means nothing
                        failed |= (f & NetSegment.Flags.PathFailed) != 0;
                    }
                    stop = TransportLine.GetNextStop(stop);
                    if (stop == l.m_stops) break;
                }
                int vehicles = l.CountVehicles((ushort)id);
                t.Append("\n" + id + " | " + catalogue.NameOf(l.Info) + " | " + l.m_lineNumber + " | " + count + " | " + vehicles + " | "
                    + (l.m_passengers.m_residentPassengers.m_averageCount + l.m_passengers.m_touristPassengers.m_averageCount) + " | " + waiting + " | " + Text.N(l.m_totalLength) + " | "
                    + State((l.m_flags & TransportLine.Flags.Complete) != 0, failed, searching, vehicles, (l.m_flags & (TransportLine.Flags.DisabledDay | TransportLine.Flags.DisabledNight)) == (TransportLine.Flags.DisabledDay | TransportLine.Flags.DisabledNight)));
            }
            return t.ToString();
        }

        /// <summary>The first thing that keeps a line from running, or "running".</summary>
        public static string State(bool complete, bool failed, bool searching, int vehicles, bool off)
        {
            return off ? "switched off by day and night" : !complete ? "not closed" : failed ? "no way between two stops" : searching ? "finding its way" : vehicles == 0 ? "no vehicles: it needs a depot that can reach it, and time" : "running";
        }

        private Stop Find(TransportInfo info, Vector2 point, int number)
        {
            Vector3 at = new Vector3(point.x, 0f, point.y);
            at.y = Singleton<TerrainManager>.instance.SampleDetailHeight(at);
            bool street = info.m_stationService == ItemClass.Service.None || info.m_transportType == TransportInfo.TransportType.Bus || info.m_transportType == TransportInfo.TransportType.Trolleybus
                || info.m_transportType == TransportInfo.TransportType.Tram;
            if (street)
            {
                NetManager net = Singleton<NetManager>.instance;
                SortedDictionary<float, ushort> near = new SortedDictionary<float, ushort>();
                for (int i = 1; i < net.m_segments.m_buffer.Length; i++)
                {
                    NetSegment s = net.m_segments.m_buffer[i];
                    if ((s.m_flags & (NetSegment.Flags.Created | NetSegment.Flags.Deleted)) != NetSegment.Flags.Created || s.Info.m_class.m_service != ItemClass.Service.Road) continue;
                    if (!s.m_bounds.Intersects(new Bounds(at, new Vector3(2 * StreetReach, 2000f, 2 * StreetReach)))) continue;
                    float away = Flat(s.GetClosestPosition(at) - at);
                    if (away <= StreetReach) near[away] = (ushort)i;
                }
                foreach (ushort segment in near.Values)
                {
                    Stop found;
                    if (Ask(info, segment, 0, at, out found) && Flat(found.At - at) <= 3 * StreetReach) return found;
                }
                throw new Refusal("stop " + number + ": no street within " + StreetReach + " m where " + info.m_transportType + " may stop; highways and roads without a pavement have none");
            }
            Building[] all = Singleton<BuildingManager>.instance.m_buildings.m_buffer;
            float best = StationReach;
            Stop platform = new Stop();
            for (int i = 1; i < all.Length; i++)
            {
                if ((all[i].m_flags & Building.Flags.Created) == 0) continue;
                float away = Flat(all[i].m_position - at);
                if (away >= best || !Serves(all[i].Info.m_buildingAI, info.m_transportType)) continue;
                Stop found;
                if (Ask(info, 0, (ushort)i, at, out found)) { best = away; platform = found; }
            }
            if (best >= StationReach) throw new Refusal("stop " + number + ": no station for " + info.m_transportType + " within " + StationReach + " m");
            return platform;
        }

        private static bool Serves(BuildingAI ai, TransportInfo.TransportType type)
        {
            TransportInfo first = ai.GetTransportLineInfo(), second = ai.GetSecondaryTransportLineInfo();
            return (object)first != null && first.m_transportType == type || (object)second != null && second.m_transportType == type;
        }

        private bool Ask(TransportInfo info, ushort segment, ushort building, Vector3 at, out Stop stop)
        {
            object[] a = new object[] { info, segment, building, (ushort)0, at, false };
            bool ok = (bool)Internals.StopPosition.Invoke(tool, a);
            stop = new Stop { At = (Vector3)a[4], Fixed = (bool)a[5] };
            return ok;
        }

        private static float Flat(Vector3 v) { return new Vector2(v.x, v.z).magnitude; }
    }
}
