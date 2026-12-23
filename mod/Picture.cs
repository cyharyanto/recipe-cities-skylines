using System.IO;
using UnityEngine;

namespace ClaudeBridge
{
    /// <summary>One picture over the game, such as a map with a proposal, so the player need not leave to see it. A click on it closes it.</summary>
    public class Picture : MonoBehaviour
    {
        private const int MaxBytes = 20 * 1024 * 1024;
        private Texture2D image;
        private GUIStyle hint;

        /// <summary>Only plain file names from the bridge's own folder, so a request cannot reach other files.</summary>
        public string Open(string file)
        {
            if (file != Path.GetFileName(file) || !file.EndsWith(".png")) throw new Refusal("the picture must be a .png name without a folder");
            FileInfo f = new FileInfo(Path.Combine(Mailbox.Pictures, file));
            if (!f.Exists) throw new Refusal("no such picture");
            if (f.Length > MaxBytes) throw new Refusal("the picture is too large");
            Texture2D fresh = new Texture2D(2, 2);
            if (!fresh.LoadImage(File.ReadAllBytes(f.FullName))) { Destroy(fresh); throw new Refusal("that file is not a picture"); }
            Close();
            image = fresh;
            return "shown until the player clicks on it";
        }

        public string Close()
        {
            if (image != null) Destroy(image);   // Unity does not free textures by itself
            image = null;
            return "closed";
        }

        public void OnGUI()
        {
            if (image == null) return;
            GUI.depth = 0;   // in front of the labels on the ground, which use a higher number
            float scale = Mathf.Min(Screen.width * 0.8f / image.width, Screen.height * 0.78f / image.height);
            Rect at = new Rect(0f, 0f, image.width * scale, image.height * scale);
            at.center = new Vector2(Screen.width / 2f, Screen.height * 0.45f);
            GUI.DrawTexture(at, image);
            if (hint == null) { hint = new GUIStyle(GUI.skin.box); hint.fontSize = Mathf.Max(14, Screen.height / 80); hint.normal.textColor = Color.white; }
            GUI.Box(new Rect(at.x, at.yMax + 4f, at.width, hint.fontSize * 2f), "Click the picture to close it", hint);
            if (Event.current.type == EventType.MouseDown && at.Contains(Event.current.mousePosition)) { Close(); Event.current.Use(); }
        }

        public void OnDestroy() { Close(); }
    }
}
