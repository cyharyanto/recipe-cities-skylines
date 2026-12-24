// Reads saved cities without starting the game, by running the game's own loading code on them. It only opens saves for
// reading. The game's code knows every older save version, and checks a tag at both ends of each section, so a wrong turn
// stops with an error instead of giving wrong numbers. Compiled on the player's computer against their own game.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Runtime.Serialization;
using System.Text;
using ColossalFramework;
using ColossalFramework.IO;
using UnityEngine;

public static class SaveReader
{
    const BindingFlags All = BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;

    // Each manager and the room its data needs. The sizes are the game's own, normally set when its scenes start. After a
    // game update, a wrong one shows up as an error in that section; its new value is in that manager's Awake.
    static readonly string[] Managers = @"
SimulationManager m_buildIndexHistory=32
LoadingManager
GameAreaManager m_areaGrid=25
TerrainManager m_rawHeights=1168561 m_blockHeights=1168561
InstanceManager
PathManager m_pathUnits=262144 m_pathfinds=0
NetManager m_nodes=32768 m_segments=36864 m_lanes=262144 m_updatedNodes=512 m_updatedSegments=576 m_adjustedSegments=576 m_nodeGrid=72900 m_segmentGrid=72900 m_tileNodesCount=1050 m_serviceSegments=42
BuildingManager m_buildings=49152 m_updatedBuildings=768 m_buildingGrid=72900 m_buildingGrid2=2025 m_serviceBuildings=20 m_tempMonumentEffect=16 m_finalMonumentEffect=16 m_tempFacultyBonus=16 m_finalFacultyBonus=16
CitizenManager m_citizens=1048576 m_units=524288 m_instances=65536 m_citizenGrid=4665600
TransferManager m_outgoingOffers=262144 m_incomingOffers=262144 m_outgoingCount=1024 m_incomingCount=1024 m_outgoingAmount=128 m_incomingAmount=128
NaturalResourceManager m_naturalResources=262144 m_areaResources=81
ImmaterialResourceManager m_localFinalResources=2293760 m_localTempResources=2293760 m_globalFinalResources=35 m_globalTempResources=35 m_totalFinalResources=35 m_totalTempResources=35 m_totalTempResourcesMul=35
ElectricityManager m_electricityGrid=65536 m_pulseGroups=1024 m_pulseUnits=32768 m_nodeGroups=32768
WaterManager m_waterGrid=65536 m_waterPulseGroups=1024 m_sewagePulseGroups=1024 m_heatingPulseGroups=1024 m_waterPulseUnits=32768 m_sewagePulseUnits=32768 m_heatingPulseUnits=32768 m_nodeData=32768
ZoneManager m_blocks=49152 m_updatedBlocks=768 m_zoneGrid=22500 m_zoneNotUsed=8 m_goodAreaFound=8
PropManager m_props=65536 m_updatedProps=1024 m_propGrid=72900
TreeManager m_trees=262144 m_updatedTrees=4096 m_treeGrid=291600
WeatherManager m_windGrid=16384
VehicleManager m_vehicles=16384 m_parkedVehicles=32768 m_updatedParked=512 m_vehicleGrid=291600 m_vehicleGrid2=2916 m_parkedGrid=291600
TransportManager m_lines=256 m_passengers=17 m_lineNumber=17
EconomyManager m_taxRates=140 m_serviceBudgetDay=42 m_serviceBudgetNight=42 m_expenses=3094 m_loanExpenses=20 m_policyExpenses=20 m_totalExpenses=20 m_income=3094 m_totalIncome=20 m_loans=3 m_investments=255
DistrictManager m_districts=128 m_parks=128 m_districtGrid=262144 m_parkGrid=262144 m_tempData=128 m_parkBuildingTypeCount=16
EventManager
DisasterManager m_hazardAmount=65536 m_evacuationMap=4096
InfoManager
AudioManager
StatisticsManager
UnlockManager
MessageManager m_recentMessages=16 m_randomMessageTimers=27
GuideManager m_serviceNotUsed=20 m_serviceNeeded=20
".Trim().Split('\n');

    static string section;

    // SaveReader OUT_FOLDER LIST, where each line of LIST is: path of a save, a tab, the name to give its result
    public static int Main(string[] args)
    {
        int failed = 0;
        foreach (string line in File.ReadAllLines(args[1]))
        {
            string[] job = line.Split('\t');
            if (job.Length != 2) continue;
            try
            {
                File.WriteAllText(Path.Combine(args[0], job[1] + ".json"), Read(job[0]));
                Console.WriteLine("ok\t" + job[1]);
            }
            catch (Exception e)
            {
                while (e.InnerException != null) e = e.InnerException;
                failed++;
                Console.WriteLine("failed\t" + job[1] + "\t" + section + ": " + e.Message);
            }
        }
        return failed == 0 ? 0 : 1;
    }

    static string Read(string path)
    {
        section = "header";
        MemoryStream data = GameData(path);
        PrepareManagers();
        SimulationManager sim = Singleton<SimulationManager>.instance;
        section = "description";
        sim.m_metaData = DataSerializer.Deserialize<SimulationMetaData>(data, DataSerializer.Mode.File);

        // The game's own loop, without its last pass, which needs the scenes of a running game.
        DataSerializer s = (DataSerializer)typeof(DataSerializer).GetConstructors(BindingFlags.NonPublic | BindingFlags.Instance)[0]
            .Invoke(new object[] { data, DataSerializer.Mode.File, false });
        uint high = s.ReadUInt16(), low = s.ReadUInt16(), version = (high << 16) | low;
        if (low <= 322 && high <= 6) { s.altVersion = high; s.version = low; }
        else if ((high & 0x8000) != 0) { s.altVersion = s.ReadUInt32(); s.version = version & 0x7fffffff; }
        else s.version = version;
        s.ReadObject<IDataContainer>();
        IList<IDataContainer> parts = (IList<IDataContainer>)Get(s, "m_objectList");
        for (int i = 0; i < parts.Count; i++)
        {
            section = parts[i].GetType().FullName;
            parts[i].Deserialize(s);
        }
        section = "end";
        if (data.Position != data.Length) throw new Exception((data.Length - data.Position) + " bytes were left unread");
        section = "report";
        return Report(sim);
    }

    static MemoryStream GameData(string path)
    {
        byte[] all;
        using (FileStream f = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite))
        {
            all = new byte[f.Length];
            for (int got = 0; got < all.Length; ) got += f.Read(all, got, all.Length - got);
        }
        BinaryReader r = new BinaryReader(new MemoryStream(all));
        if (new string(r.ReadChars(4)) != "CRAP") throw new Exception("this is not a file of the game");
        r.ReadUInt16(); r.ReadString(); r.ReadString(); r.ReadUInt32(); r.ReadString();
        int count = r.ReadInt32();
        long start = r.ReadInt64();
        for (int i = 0; i < count; i++)
        {
            r.ReadString(); r.ReadString();
            int type = r.ReadInt32();
            long at = r.ReadInt64(), size = r.ReadInt64();
            if (type == 52) return new MemoryStream(all, (int)(start + at), (int)size);   // 52: the city itself, beside its pictures
        }
        throw new Exception("no city in this file");
    }

    static void PrepareManagers()
    {
        foreach (string line in Managers)
        {
            string[] words = line.Trim().Split(' ');
            Type type = typeof(BuildingManager).Assembly.GetType(words[0]);
            object manager = Empty(type);
            for (int i = 1; i < words.Length; i++)
            {
                string[] room = words[i].Split('=');
                FieldInfo f = Field(type, room[0]);
                f.SetValue(manager, Room(f.FieldType, int.Parse(room[1])));
            }
            typeof(Singleton<>).MakeGenericType(type).GetField("sInstance", All).SetValue(null, manager);
        }
        FieldInfo profiler = Field(typeof(LoadingManager), "m_loadingProfilerSimulation");
        profiler.SetValue(Singleton<LoadingManager>.instance, Activator.CreateInstance(profiler.FieldType));
        Set(Singleton<StatisticsManager>.instance, "m_statistics", new StatisticArray());

        object pause = FormatterServices.GetUninitializedObject(typeof(SavedBool));
        Set(pause, "m_Synced", true);   // so that it does not look for the player's settings
        Set(Singleton<SimulationManager>.instance, "m_pauseOnLoad", pause);

        object water = Empty(typeof(WaterSimulation));
        FieldInfo status = Field(typeof(WaterSimulation), "m_simulationStatus");
        status.SetValue(water, Enum.Parse(status.FieldType, "Terminated"));   // or it waits for a thread that does not run
        Set(water, "m_waterBuffers", new WaterSimulation.Cell[][] { new WaterSimulation.Cell[1168561], new WaterSimulation.Cell[1168561] });
        foreach (string bits in new string[] { "m_waterExists1", "m_waterExists2", "m_waterExists3" }) Set(water, bits, new ulong[64]);
        TerrainPatch[] patches = new TerrainPatch[81];
        for (int i = 0; i < 81; i++) patches[i] = (TerrainPatch)FormatterServices.GetUninitializedObject(typeof(TerrainPatch));
        Set(Singleton<TerrainManager>.instance, "m_waterSimulation", water);
        Set(Singleton<TerrainManager>.instance, "m_patches", patches);
    }

    // A manager without the engine: its lists exist, the rest is left alone.
    static object Empty(Type type)
    {
        object made = FormatterServices.GetUninitializedObject(type);
        for (Type t = type; t != null && t != typeof(object); t = t.BaseType)
            foreach (FieldInfo f in t.GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly))
                if (f.FieldType == typeof(object) || (f.FieldType.IsGenericType && f.FieldType.IsClass && !f.FieldType.IsAbstract
                    && f.FieldType.GetConstructor(Type.EmptyTypes) != null))
                    f.SetValue(made, Activator.CreateInstance(f.FieldType));
        return made;
    }

    static object Room(Type type, int size)
    {
        if (!type.IsArray)   // the game's own Array8, Array16 and Array32
            return Activator.CreateInstance(type, Convert.ChangeType(size, type.GetConstructors()[0].GetParameters()[0].ParameterType));
        Type item = type.GetElementType();
        Array made = Array.CreateInstance(item, size);
        if (item.IsClass && item.IsGenericType) for (int i = 0; i < size; i++) made.SetValue(Activator.CreateInstance(item), i);
        return made;
    }

    static FieldInfo Field(Type type, string name)
    {
        for (Type t = type; t != null; t = t.BaseType)
        {
            FieldInfo f = t.GetField(name, All | BindingFlags.DeclaredOnly);
            if (f != null) return f;
        }
        throw new Exception("this game version has no " + type.Name + "." + name);
    }

    static object Get(object from, string name) { return Field(from.GetType(), name).GetValue(from); }
    static void Set(object on, string name, object value) { Field(on.GetType(), name).SetValue(on, value); }

    // ---- what is told about a city ----

    static string Report(SimulationManager sim)
    {
        District city = Singleton<DistrictManager>.instance.m_districts.m_buffer[0];   // 0 is the whole city
        EconomyManager money = Singleton<EconomyManager>.instance;
        int loans = 0;
        foreach (object loan in (Array)Get(money, "m_loans")) if ((int)Get(loan, "m_amountLeft") > 0) loans++;
        return Object(
            Pair("map", Text(sim.m_metaData.m_MapName)),
            Pair("date", Text(sim.m_metaData.m_currentDateTime.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture))),
            Pair("frame", Get(sim, "m_currentFrameIndex")),
            Pair("buildIndex", Get(sim, "m_currentBuildIndex")),
            Pair("people", city.m_populationData.m_finalCount),
            Pair("happiness", city.m_finalHappiness),
            Pair("unemployment", city.GetUnemployment()),
            Pair("traffic", Singleton<VehicleManager>.instance.m_lastTrafficFlow),
            Pair("tiles", Singleton<GameAreaManager>.instance.m_areaCount),
            Pair("cash", (long)Get(money, "m_cashAmount") / 100),
            Pair("loans", loans),
            Pair("limits", Object(
                Limit("electricity", city.GetElectricityConsumption(), city.GetElectricityCapacity()),
                Limit("water", city.GetWaterConsumption(), city.GetWaterCapacity()),
                Limit("sewage", city.GetSewageAccumulation(), city.GetSewageCapacity()),
                Limit("garbage-processing", city.GetGarbageAccumulation(), city.GetIncinerationCapacity()),
                Limit("jails", city.GetCriminalAmount() + city.GetExtraCriminals(), city.GetCriminalCapacity()),
                Limit("elementary", city.GetEducation1Need(), city.GetEducation1Capacity()),
                Limit("high-school", city.GetEducation2Need(), city.GetEducation2Capacity()))),
            Pair("zones", Zones()),
            Pair("segments", Segments()),
            Pair("slopes", Slopes()),
            Pair("buildings", Buildings()),
            Pair("lines", Lines()),
            Pair("history", History()));
    }

    static string Limit(string name, long used, long capacity) { return Pair(name, "[" + used + "," + capacity + "]"); }

    // each kind of zone: cells in use, cells painted
    static string Zones()
    {
        int[] cells = new int[32], used = new int[32];
        foreach (ZoneBlock b in Singleton<ZoneManager>.instance.m_blocks.m_buffer)
        {
            if ((b.m_flags & ZoneBlock.FLAG_CREATED) == 0) continue;
            for (int z = 0; z < 8; z++) for (int x = 0; x < 4; x++)
            {
                ulong cell = 1UL << ((z << 3) | x);
                if ((b.m_valid & cell) == 0) continue;
                int zone = (int)b.GetZone(x, z);
                cells[zone]++;
                if (((b.m_occupied1 | b.m_occupied2) & cell) != 0) used[zone]++;
            }
        }
        List<string> t = new List<string>();
        for (int i = (int)ItemClass.Zone.ResidentialLow; i <= (int)ItemClass.Zone.Office; i++)
            t.Add(Limit(((ItemClass.Zone)i).ToString(), used[i], cells[i]));
        return Object(t.ToArray());
    }

    // name, build number, x and z of both ends, 1 if it came with the map
    static string Segments()
    {
        NetManager net = Singleton<NetManager>.instance;
        List<string> t = new List<string>();
        foreach (NetSegment s in net.m_segments.m_buffer)
        {
            if ((s.m_flags & (NetSegment.Flags.Created | NetSegment.Flags.Deleted)) != NetSegment.Flags.Created) continue;
            t.Add("[" + Text(PrefabCollection<NetInfo>.PrefabName(s.m_infoIndex)) + "," + s.m_buildIndex + "," + At(net.m_nodes.m_buffer[s.m_startNode].m_position)
                + "," + At(net.m_nodes.m_buffer[s.m_endNode].m_position) + "," + ((s.m_flags & NetSegment.Flags.Untouchable) != 0 ? 1 : 0) + "]");
        }
        return "[" + string.Join(",", t.ToArray()) + "]";
    }

    // for each of the segments above, in the same order: how much the land under its middle rises to the east and to the north, in metres per km
    static string Slopes()
    {
        NetManager net = Singleton<NetManager>.instance;
        ushort[] land = (ushort[])Field(typeof(TerrainManager), "m_rawHeights").GetValue(Singleton<TerrainManager>.instance);
        List<string> t = new List<string>();
        foreach (NetSegment s in net.m_segments.m_buffer)
        {
            if ((s.m_flags & (NetSegment.Flags.Created | NetSegment.Flags.Deleted)) != NetSegment.Flags.Created) continue;
            Vector3 p = (net.m_nodes.m_buffer[s.m_startNode].m_position + net.m_nodes.m_buffer[s.m_endNode].m_position) * 0.5f;
            t.Add("[" + Rise(Ground(land, p.x + 32f, p.z) - Ground(land, p.x - 32f, p.z)) + "," + Rise(Ground(land, p.x, p.z + 32f) - Ground(land, p.x, p.z - 32f)) + "]");
        }
        return "[" + string.Join(",", t.ToArray()) + "]";
    }

    static int Rise(float metres) { return (int)Math.Round(metres / 64f * 1000f); }   // both sides are measured 64 m apart

    // The land as the map or the player shaped it, before roads levelled it: a point every 16 m, in 64ths of a metre.
    static float Ground(ushort[] land, float x, float z)
    {
        int i = Math.Max(0, Math.Min(1080, (int)Math.Round((x + 8640f) / 16f))), j = Math.Max(0, Math.Min(1080, (int)Math.Round((z + 8640f) / 16f)));
        return land[j * 1081 + i] / 64f;
    }

    // name, build number, x and z, 1 if it came with the map or is a part of a larger building
    static string Buildings()
    {
        List<string> t = new List<string>();
        foreach (Building b in Singleton<BuildingManager>.instance.m_buildings.m_buffer)
        {
            if ((b.m_flags & (Building.Flags.Created | Building.Flags.Deleted)) != Building.Flags.Created) continue;
            t.Add("[" + Text(PrefabCollection<BuildingInfo>.PrefabName(b.m_infoIndex)) + "," + b.m_buildIndex + "," + At(b.m_position)
                + "," + ((b.m_flags & Building.Flags.Untouchable) != 0 || b.m_parentBuilding != 0 ? 1 : 0) + "]");
        }
        return "[" + string.Join(",", t.ToArray()) + "]";
    }

    static string Lines()
    {
        Dictionary<string, int> count = new Dictionary<string, int>();
        foreach (TransportLine l in Singleton<TransportManager>.instance.m_lines.m_buffer)
        {
            if ((l.m_flags & TransportLine.Flags.Complete) == 0 || (l.m_flags & TransportLine.Flags.Temporary) != 0) continue;
            string kind = PrefabCollection<TransportInfo>.PrefabName(l.m_infoIndex) ?? "unknown";
            count[kind] = (count.ContainsKey(kind) ? count[kind] : 0) + 1;
        }
        List<string> t = new List<string>();
        foreach (KeyValuePair<string, int> k in count) t.Add(Pair(k.Key, k.Value));
        return Object(t.ToArray());
    }

    // each statistic: its first frame, its last frame, and the values between them, oldest first
    static string History()
    {
        List<string> t = new List<string>();
        foreach (StatisticType type in new StatisticType[] { StatisticType.EducatedCount, StatisticType.ElectricityCapacity, StatisticType.WaterCapacity,
            StatisticType.SewageCapacity, StatisticType.IncinerationCapacity })
        {
            StatisticBase s = Singleton<StatisticsManager>.instance.Get(type);
            if (s == null) continue;   // an older save may not have it
            List<StatisticBase> kinds = new List<StatisticBase>();
            if (s is StatisticArray) { for (int i = 0; s.Get(i) != null; i++) kinds.Add(s.Get(i)); } else kinds.Add(s);
            if (kinds.Count == 0) continue;
            int length = int.MaxValue;
            foreach (StatisticBase k in kinds) length = Math.Min(length, (int)(uint)Get(k, "m_index"));
            string[] sums = new string[length];
            for (int i = 0; i < length; i++)
            {
                long sum = 0;
                foreach (StatisticBase k in kinds) sum += Convert.ToInt64(((Array)Get(k, "m_buffer")).GetValue(i));
                sums[i] = sum.ToString(CultureInfo.InvariantCulture);
            }
            t.Add(Pair(type.ToString(), "[" + Get(kinds[0], "m_startFrame") + "," + Get(kinds[0], "m_endFrame") + ",[" + string.Join(",", sums) + "]]"));
        }
        return Object(t.ToArray());
    }

    static string At(Vector3 p) { return p.x.ToString("0.#", CultureInfo.InvariantCulture) + "," + p.z.ToString("0.#", CultureInfo.InvariantCulture); }
    static string Pair(string name, object value) { return Text(name) + ":" + Convert.ToString(value, CultureInfo.InvariantCulture); }
    static string Object(params string[] pairs) { return "{" + string.Join(",", pairs) + "}"; }

    static string Text(string s)
    {
        StringBuilder t = new StringBuilder("\"");
        foreach (char c in s ?? "") t.Append(c == '"' || c == '\\' ? "\\" + c : c < 32 || c > 126 ? "\\u" + ((int)c).ToString("x4") : c.ToString());
        return t.Append('"').ToString();
    }
}
