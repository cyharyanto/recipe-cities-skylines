using System;
using ColossalFramework;
using ICities;
using UnityEngine;

namespace ClaudeBridge
{
    public class Mod : IUserMod
    {
        public string Name { get { return "Claude Bridge"; } }
        public string Description { get { return "Lets Claude survey and, once you allow it in-game, build your city."; } }
    }

    /// <summary>
    /// A session lives exactly as long as a loaded city. Permission, the prefab catalogue and
    /// any queued work all belong to it, so none of them can carry over into another city.
    /// </summary>
    public class SessionLoader : LoadingExtensionBase
    {
        internal static volatile Session Current;
        private GameObject host;

        public override void OnLevelLoaded(LoadMode mode)
        {
            End();
            if (mode != LoadMode.NewGame && mode != LoadMode.LoadGame && mode != LoadMode.NewGameFromScenario) return;
            try
            {
                Current = new Session();
                host = new GameObject("ClaudeBridge");
                host.AddComponent<Panel>();
                host.AddComponent<SketchNotes>().Sketch = Current.Sketch;
                Current.Picture = host.AddComponent<Picture>();
            }
            catch (Exception e)
            {
                // A game update that moved an internal must disable the bridge, not the player's city.
                Current = null;
                Mailbox.WriteState("state=failed\nreason=" + e.Message);
                Debug.LogError("[ClaudeBridge] disabled: " + e);
            }
        }

        public override void OnLevelUnloading() { End(); }
        public override void OnReleased() { End(); }

        private void End()
        {
            if (Current != null) Mailbox.WriteState("state=no-city");
            Current = null;
            if (host != null) UnityEngine.Object.Destroy(host);
            host = null;
        }
    }
}
