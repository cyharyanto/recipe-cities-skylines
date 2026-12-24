using System;
using System.Collections.Generic;
using System.Text;
using ColossalFramework;

namespace ClaudeBridge
{
    /// <summary>
    /// The city's vital signs, today and over its whole life. The game's own panels show the same figures one view at a time,
    /// and its save keeps the history. This only reads them; what they mean is decided outside the mod. Simulation thread.
    /// </summary>
    public static class Vitals
    {
        private const int KeptByGame = 256;   // the most values the game stores for one statistic
        private const int Shown = 48;         // enough to see a turn, few enough to read

        public static string Now()
        {
            District d = Singleton<DistrictManager>.instance.m_districts.m_buffer[0];   // 0 is the whole city
            StringBuilder t = new StringBuilder("name used capacity");
            Limit(t, "electricity", d.GetElectricityConsumption(), d.GetElectricityCapacity());
            Limit(t, "water", d.GetWaterConsumption(), d.GetWaterCapacity());
            Limit(t, "sewage", d.GetSewageAccumulation(), d.GetSewageCapacity());
            Limit(t, "heating", d.GetHeatingConsumption(), d.GetHeatingCapacity());
            Limit(t, "garbage-processing", d.GetGarbageAccumulation(), d.GetIncinerationCapacity());
            Limit(t, "landfill", d.GetGarbageAmount(), d.GetGarbageCapacity());
            Limit(t, "jails", d.GetCriminalAmount() + d.GetExtraCriminals(), d.GetCriminalCapacity());
            Limit(t, "hospital-beds", d.GetSickCount(), d.GetHealCapacity());
            Limit(t, "cemeteries", d.GetDeadAmount(), d.GetDeadCapacity());
            Limit(t, "elementary", d.GetEducation1Need(), d.GetEducation1Capacity());
            Limit(t, "high-school", d.GetEducation2Need(), d.GetEducation2Capacity());
            Limit(t, "university", d.GetEducation3Need(), d.GetEducation3Capacity());
            t.Append("\nname value");
            Value(t, "population", d.m_populationData.m_finalCount);
            Value(t, "children", d.m_childData.m_finalCount);
            Value(t, "teens", d.m_teenData.m_finalCount);
            Value(t, "young-adults", d.m_youngData.m_finalCount);
            Value(t, "adults", d.m_adultData.m_finalCount);
            Value(t, "seniors", d.m_seniorData.m_finalCount);
            Value(t, "births", d.m_birthData.m_finalCount);
            Value(t, "deaths", d.m_deathData.m_finalCount);
            Value(t, "waiting-for-hearse", d.GetDeadCount());
            Value(t, "cremation-capacity", d.GetCremateCapacity());
            Value(t, "jobs", d.GetWorkplaceCount());
            Value(t, "employed", d.GetWorkerCount());
            Value(t, "unemployment", d.GetUnemployment());
            Value(t, "unemployed-uneducated", d.m_educated0Data.m_finalUnemployed);
            Value(t, "unemployed-educated", d.m_educated1Data.m_finalUnemployed);
            Value(t, "unemployed-well-educated", d.m_educated2Data.m_finalUnemployed);
            Value(t, "unemployed-highly-educated", d.m_educated3Data.m_finalUnemployed);
            Value(t, "workers-uneducated", d.m_educated0Data.m_finalEligibleWorkers);
            Value(t, "workers-educated", d.m_educated1Data.m_finalEligibleWorkers);
            Value(t, "workers-well-educated", d.m_educated2Data.m_finalEligibleWorkers);
            Value(t, "workers-highly-educated", d.m_educated3Data.m_finalEligibleWorkers);
            Value(t, "open-jobs-shops", d.m_commercialData.m_finalEmptyCount);
            Value(t, "open-jobs-industry", d.m_industrialData.m_finalEmptyCount);
            Value(t, "open-jobs-offices", d.m_officeData.m_finalEmptyCount);
            Value(t, "open-jobs-services", d.m_playerData.m_finalEmptyCount);
            Value(t, "happiness", d.m_finalHappiness);
            Value(t, "health", d.m_residentialData.m_finalHealth);
            Value(t, "crime", d.m_finalCrimeRate);
            Value(t, "land-value", d.GetLandValue());
            Value(t, "ground-pollution", d.GetGroundPollution());
            Value(t, "drinking-water-pollution", d.GetWaterPollution());
            Value(t, "traffic-flow", Singleton<VehicleManager>.instance.m_lastTrafficFlow);
            WeatherManager weather = Singleton<WeatherManager>.instance;
            WeatherProperties climate = weather.m_properties;
            Value(t, "temperature", (long)Math.Round(weather.m_currentTemperature));
            if (climate != null)
                Value(t, "coldest", (long)Math.Round(Math.Min(climate.m_minTemperatureDay, Math.Min(climate.m_minTemperatureNight, Math.Min(climate.m_minTemperatureRain, climate.m_minTemperatureFog)))));
            return t.ToString();
        }

        private static void Limit(StringBuilder t, string name, long used, long capacity) { t.Append("\n" + name + " " + used + " " + capacity); }
        private static void Value(StringBuilder t, string name, long value) { t.Append("\n" + name + " " + value); }

        // Statistics that are kept per kind (such as per level of education) and mean something as a sum.
        private static readonly Dictionary<StatisticType, int> Parts = new Dictionary<StatisticType, int>
        {
            { StatisticType.EducatedCount, 4 }, { StatisticType.Unemployed, 4 }, { StatisticType.EligibleWorkers, 4 },
            { StatisticType.WorkplaceCount, 4 }, { StatisticType.JobVacancyCount, 4 }, { StatisticType.AbandonedBuildings, 4 },
            { StatisticType.StudentCount, 3 },
        };

        private static readonly StatisticType[] Told =
        {
            StatisticType.EducatedCount, StatisticType.CityHappiness, StatisticType.TrafficFlow, StatisticType.BirthRate, StatisticType.DeathRate,
            StatisticType.MoveRate, StatisticType.Unemployed, StatisticType.EligibleWorkers, StatisticType.WorkplaceCount, StatisticType.JobVacancyCount,
            StatisticType.AbandonedBuildings, StatisticType.GarbagePiles, StatisticType.GarbageAmount, StatisticType.DeadAmount, StatisticType.PrisonerAmount,
            StatisticType.GroundPollution, StatisticType.WaterPollution, StatisticType.StudentCount, StatisticType.PlayerMoney,
        };

        public static string History()
        {
            StringBuilder t = new StringBuilder("name | from | to | values, oldest first");
            foreach (StatisticType type in Told)
            {
                StatisticBase s = Singleton<StatisticsManager>.instance.Get(type);
                if (s == null) continue;   // an older save may not have it
                double[] sum = new double[KeptByGame];
                int count = 0;
                DateTime from = DateTime.MinValue, to = DateTime.MinValue;
                if (!Parts.ContainsKey(type)) s.GetValues(sum, out count, out from, out to);
                else
                    for (int i = 0; i < Parts[type]; i++)
                    {
                        StatisticBase part = s.Get(i);
                        if (part != null) part.AddValues(sum, ref count, ref from, ref to);
                    }
                if (count == 0) continue;
                t.Append("\n" + type + " | " + from.ToString("yyyy-MM-dd") + " | " + to.ToString("yyyy-MM-dd") + " |");
                foreach (double v in Condense(sum, count, Shown)) t.Append(" " + Text.N((float)v));
            }
            return t.ToString();
        }

        /// <summary>At most 'most' averages over equal stretches of the first 'count' values, in order.</summary>
        public static double[] Condense(double[] values, int count, int most)
        {
            int n = Math.Min(count, most);
            double[] result = new double[n];
            for (int i = 0; i < n; i++)
            {
                int start = i * count / n, end = (i + 1) * count / n;
                for (int j = start; j < end; j++) result[i] += values[j] / (end - start);
            }
            return result;
        }
    }
}
