using System.Collections.Generic;
using ColossalFramework.Math;
using UnityEngine;

namespace ClaudeBridge
{
    /// <summary>A proposal drawn on the ground for the player to look at. It is paint, not city: nothing is built, paid or saved.</summary>
    public class Sketch : IRenderableManager
    {
        private struct Mark { public Color Colour; public Vector2[] Points; public float Width; public bool Closed; }
        private struct Note { public Vector2 At; public string Text; }

        private const int MaxMarks = 60, MaxPoints = 400, MaxNotes = 40;   // every piece costs drawing time in each frame
        private const float Lowest = -1f, Highest = 1280f;                 // the whole height of the world, as the game's tools use
        private static readonly Sketch only = new Sketch();
        private static bool registered;

        private readonly List<Mark> marks = new List<Mark>();
        private readonly List<Note> notes = new List<Note>();
        private int points;

        private static readonly Dictionary<string, Color> Colours = new Dictionary<string, Color>
        {
            { "green", new Color(0.30f, 0.80f, 0.35f) }, { "blue", new Color(0.20f, 0.55f, 1f) }, { "yellow", new Color(1f, 0.80f, 0.10f) },
            { "pine", new Color(0.05f, 0.50f, 0.25f) }, { "brown", new Color(0.75f, 0.42f, 0.12f) }, { "teal", new Color(0f, 0.75f, 0.70f) },
            { "white", new Color(0.95f, 0.95f, 0.95f) }, { "pink", new Color(0.95f, 0.20f, 0.50f) },
        };

        /// <summary>Main thread. The game keeps its list of drawers for as long as it runs and cannot forget one, so there is one for all cities.</summary>
        public static Sketch Open()
        {
            if (!registered) { RenderManager.RegisterRenderableManager(only); registered = true; }
            only.Clear();
            return only;
        }

        /// <summary>The player's own switch. It only hides: a cleared or freshly drawn sketch is visible again.</summary>
        public bool Hidden;
        public bool Empty { get { return marks.Count == 0 && notes.Count == 0; } }

        public void Clear() { marks.Clear(); notes.Clear(); points = 0; Hidden = false; }

        public string Add(string colour, float width, Vector2[] line, bool closed)
        {
            Color c;
            if (!Colours.TryGetValue(colour.ToLowerInvariant(), out c))
                throw new Refusal("colour must be one of: " + string.Join(", ", new List<string>(Colours.Keys).ToArray()));
            if (line.Length < (closed ? 3 : 2)) throw new Refusal("too few points");
            if (width < 2f || width > 100f) throw new Refusal("width must be from 2 to 100");
            if (marks.Count >= MaxMarks || points + line.Length > MaxPoints) throw new Refusal("the sketch is full; clear it first");
            Mark m = new Mark();
            m.Colour = c; m.Width = width; m.Points = line; m.Closed = closed;
            marks.Add(m);
            points += line.Length;
            return "drawn";
        }

        public string AddNote(Vector2 at, string text)
        {
            if (notes.Count >= MaxNotes) throw new Refusal("the sketch has too many notes; clear it first");
            Note n = new Note();
            n.At = at; n.Text = text;
            notes.Add(n);
            return "written";
        }

        public void EndOverlay(RenderManager.CameraInfo camera)
        {
            if (Hidden || marks.Count == 0) return;
            OverlayEffect paint = RenderManager.instance.OverlayEffect;
            foreach (Mark m in marks)
            {
                Color line = m.Colour, fill = m.Colour;
                line.a = 0.85f; fill.a = 0.22f;
                if (m.Closed && m.Points.Length == 4)
                    paint.DrawQuad(camera, fill, new Quad3(Flat(m.Points[0]), Flat(m.Points[1]), Flat(m.Points[2]), Flat(m.Points[3])), Lowest, Highest, false, true);
                for (int i = 0; i < m.Points.Length - (m.Closed ? 0 : 1); i++)
                    paint.DrawSegment(camera, line, new Segment3(Flat(m.Points[i]), Flat(m.Points[(i + 1) % m.Points.Length])), m.Width, 0f, Lowest, Highest, false, true);
            }
        }

        /// <summary>Called from a behaviour's OnGUI. Text cannot lie on the ground, so it floats at its place on the screen.</summary>
        public void DrawNotes(GUIStyle style)
        {
            Camera camera = Camera.main;
            if (Hidden || camera == null) return;
            foreach (Note n in notes)
            {
                Vector3 p = Flat(n.At);
                p.y = TerrainManager.instance.SampleRawHeightSmooth(p) + 12f;
                Vector3 s = camera.WorldToScreenPoint(p);
                if (s.z <= 0f) continue;   // behind the camera
                GUIContent c = new GUIContent(n.Text);
                Vector2 size = style.CalcSize(c);
                GUI.Label(new Rect(s.x - size.x / 2f, Screen.height - s.y - size.y / 2f, size.x, size.y), c, style);
            }
        }

        private static Vector3 Flat(Vector2 p) { return new Vector3(p.x, 0f, p.y); }

        public string GetName() { return "ClaudeBridge sketch"; }
        public DrawCallData GetDrawCallData() { return default(DrawCallData); }
        public void BeginRendering(RenderManager.CameraInfo c) { }
        public void EndRendering(RenderManager.CameraInfo c) { }
        public void BeginOverlay(RenderManager.CameraInfo c) { }
        public void UndergroundOverlay(RenderManager.CameraInfo c) { }
        public void CheckReferences() { }
        public void InitRenderData() { }
        public bool CalculateGroupData(int x, int z, int layer, ref int v, ref int t, ref int o, ref RenderGroup.VertexArrays a) { return false; }
        public void PopulateGroupData(int x, int z, int layer, ref int v, ref int t, Vector3 at, RenderGroup.MeshData d, ref Vector3 min, ref Vector3 max,
            ref float far, ref float instance, ref bool maps) { }
    }

    /// <summary>Lives as long as the loaded city, and takes the sketch down with it.</summary>
    public class SketchNotes : MonoBehaviour
    {
        public Sketch Sketch;
        private GUIStyle style;

        public void OnGUI()
        {
            if (Event.current.type != EventType.Repaint) return;
            if (style == null)
            {
                Texture2D back = new Texture2D(1, 1);
                back.SetPixel(0, 0, new Color(0f, 0f, 0f, 0.72f));
                back.Apply();
                style = new GUIStyle(GUI.skin.label);
                style.fontSize = Mathf.Max(14, Screen.height / 75);
                style.fontStyle = FontStyle.Bold;
                style.padding = new RectOffset(9, 9, 5, 5);
                style.normal.textColor = Color.white;
                style.normal.background = back;
            }
            GUI.depth = 10;
            Sketch.DrawNotes(style);
        }

        public void OnDestroy() { if (Sketch != null) Sketch.Clear(); }
    }
}
