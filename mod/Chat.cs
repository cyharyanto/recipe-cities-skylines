using System;
using System.Collections.Generic;
using ColossalFramework.UI;
using UnityEngine;

namespace ClaudeBridge
{
    /// <summary>
    /// The conversation of one session. The player's lines are handed to the mailbox with what
    /// "here" means at that moment (where the camera looks), so "a park here" can be understood.
    /// </summary>
    public class Chat
    {
        private const int KeptLines = 60;
        private readonly Mailbox mailbox;
        private readonly Queue<string> lines = new Queue<string>();

        public Chat(Mailbox mailbox) { this.mailbox = mailbox; }
        public int Version { get; private set; }
        public string Transcript { get { return string.Join("\n", lines.ToArray()); } }

        public void PlayerSays(string text, string context)
        {
            text = OneLine(text);
            if (text.Length == 0) return;
            string failure = mailbox.Post("player " + context, text);
            Add("You: " + text);
            if (failure != null) Add("(not delivered: " + failure + ")");
        }

        /// <summary>Tells Claude about something the player did with the button rather than in words.</summary>
        public void GameSays(string text) { mailbox.Post("game", OneLine(text)); }

        public void ClaudeSays(string text) { Add("Claude: " + text); }

        private void Add(string line)
        {
            lines.Enqueue(line);
            while (lines.Count > KeptLines) lines.Dequeue();
            Version++;
        }

        private static string OneLine(string s) { return s.Replace("\r", " ").Replace("\n", " ").Trim(); }
    }

    /// <summary>Where the player put the box and how large they made it. Kept between cities, and always brought back onto the screen.</summary>
    public struct Place
    {
        public const float MinWidth = 300f, MinHeight = 210f;
        public float X, Y, Width, Height;

        public Place(float x, float y, float width, float height) { X = x; Y = y; Width = width; Height = height; }

        /// <summary>The screen may be smaller than the one the box was placed on.</summary>
        public Place Within(float screenWidth, float screenHeight)
        {
            float w = Clamp(Width, MinWidth, Math.Max(MinWidth, screenWidth)), h = Clamp(Height, MinHeight, Math.Max(MinHeight, screenHeight));
            return new Place(Clamp(X, 0f, Math.Max(0f, screenWidth - w)), Clamp(Y, 0f, Math.Max(0f, screenHeight - h)), w, h);
        }

        public override string ToString() { return Text.N(X) + " " + Text.N(Y) + " " + Text.N(Width) + " " + Text.N(Height); }

        /// <summary>Anything that is not four numbers gives the other place, so a damaged file never costs the player the box.</summary>
        public static Place Parse(string s, Place otherwise)
        {
            string[] w = (s ?? "").Split(new char[] { ' ', '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries);
            float[] v = new float[4];
            if (w.Length != 4) return otherwise;
            for (int i = 0; i < 4; i++)
                if (!float.TryParse(w[i], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out v[i]) || float.IsNaN(v[i]) || float.IsInfinity(v[i]))
                    return otherwise;
            return new Place(v[0], v[1], v[2], v[3]);
        }

        private static float Clamp(float v, float low, float high) { return Math.Min(high, Math.Max(low, v)); }
    }

    /// <summary>
    /// What the player sees of a text that is longer than its window. It follows the newest line until the player scrolls up, and
    /// follows again once they are back at the end, so reading something older is never interrupted.
    /// </summary>
    public class Reading
    {
        private const float Near = 6f;   // pixels; the game rounds positions
        private float view = -1f, content = -1f;
        public bool Following { get; private set; }
        public Reading() { Following = true; }

        /// <summary>Where the text should stand now, given where the player left it.</summary>
        public float Position(float at, float viewHeight, float contentHeight)
        {
            float end = Math.Max(0f, contentHeight - viewHeight);
            if (viewHeight == view && contentHeight == content) Following = at >= end - Near;   // only the player can have moved it
            view = viewHeight;
            content = contentHeight;
            return Following ? end : Math.Min(at, end);
        }

        public void ToTheEnd() { Following = true; content = -1f; }
    }

    /// <summary>
    /// The player's side of the bridge, and the only code path that grants permission to build.
    /// It uses the game's own text field: while one has focus, the game itself ignores camera keys
    /// and shortcuts, so typing never drives the city.
    /// </summary>
    public class Panel : MonoBehaviour
    {
        private const float Pad = 8f, Row = 28f, Title = 32f, Bar = 12f, PlanWidth = 92f, Grip = 18f, StepRows = 6f, StepRow = 15f, StepsHeight = StepRows * StepRow + Pad;
        private static readonly Place AtFirst = new Place(10f, 70f, 420f, 300f);
        private readonly Reading reading = new Reading();
        private Place place;
        private float keepPlaceAt = -1f;
        private UIPanel window, body;
        private UIDragHandle handle;
        private UIButton fold;
        private UIScrollablePanel history;
        private UIScrollbar bar;
        private UISlicedSprite track;
        private UIResizeHandle grip;
        private UILabel title, transcript, note, doing, steps;
        private UIPanel strip, stepList;
        private UITextField entry;
        private UIButton permission, plan, unfold;
        private int shownSteps = -1;
        private static readonly Color32 Busy = new Color32(200, 130, 30, 255), Idle = new Color32(60, 120, 80, 255), Away = new Color32(110, 110, 110, 255);
        private int shownVersion = -1;
        private bool claudeListening;
        private float nextPresence;

        private void Start()
        {
            window = (UIPanel)UIView.GetAView().AddUIComponent(typeof(UIPanel));
            window.name = "ClaudeChat";
            window.backgroundSprite = "MenuPanel2";
            Vector2 screen = UIView.GetAView().GetScreenResolution();
            bool unfolded = Mailbox.Recall("steps") == "open";
            place = Place.Parse(Mailbox.Recall("chat-box"), AtFirst).Within(screen.x, screen.y);
            window.size = new Vector2(place.Width, place.Height);
            window.relativePosition = new Vector3(place.X, place.Y);

            handle = window.AddUIComponent<UIDragHandle>();
            handle.relativePosition = Vector3.zero;
            handle.target = window;
            title = Label(window, Pad, 9f, 100f);

            fold = Button(window, 0f, 4f, 24f, "-");
            fold.eventClick += delegate
            {
                bool open = !body.isVisible;
                body.isVisible = grip.isVisible = open;
                window.minimumSize = open ? Smallest() : Vector2.zero;
                window.height = open ? place.Height : Title;
                fold.text = open ? "-" : "+";
            };

            body = window.AddUIComponent<UIPanel>();
            body.relativePosition = new Vector3(0f, Title);

            strip = body.AddUIComponent<UIPanel>();
            strip.backgroundSprite = "GenericPanel";
            strip.relativePosition = new Vector3(Pad, Pad);
            doing = Label(strip, 6f, 5f, 100f);
            doing.textScale = 0.8f;
            unfold = Button(strip, 0f, 0f, 24f, unfolded ? "-" : "+");
            unfold.tooltip = "Show or hide the last steps";
            unfold.eventClick += delegate
            {
                // The conversation keeps its size: the window grows and shrinks by what is folded.
                bool open = !stepList.isVisible;
                stepList.isVisible = open;
                unfold.text = open ? "-" : "+";
                window.minimumSize = Vector2.zero;
                window.height += open ? StepsHeight : -StepsHeight;
                window.minimumSize = Smallest();
                Arrange();
                Mailbox.Remember("steps", open ? "open" : "folded");
            };
            stepList = body.AddUIComponent<UIPanel>();
            stepList.clipChildren = true;
            stepList.isVisible = unfolded;
            stepList.relativePosition = new Vector3(Pad + 6f, Pad + Row);
            steps = Label(stepList, 0f, 0f, 100f);
            steps.textScale = 0.7f;
            steps.textColor = new Color32(190, 205, 215, 255);

            history = body.AddUIComponent<UIScrollablePanel>();
            history.clipChildren = true;
            history.autoLayout = false;
            history.scrollWheelDirection = UIOrientation.Vertical;
            history.builtinKeyNavigation = true;   // without it the panel ignores the mouse wheel
            transcript = Label(history, 0f, 0f, 100f);
            transcript.wordWrap = true;
            transcript.autoHeight = true;

            bar = body.AddUIComponent<UIScrollbar>();
            bar.orientation = UIOrientation.Vertical;
            bar.minValue = 0f;
            bar.value = 0f;
            bar.incrementAmount = 60f;
            bar.autoHide = true;
            track = bar.AddUIComponent<UISlicedSprite>();
            track.relativePosition = Vector3.zero;
            track.spriteName = "ScrollbarTrack";
            bar.trackObject = track;
            UISlicedSprite thumb = track.AddUIComponent<UISlicedSprite>();
            thumb.relativePosition = Vector3.zero;
            thumb.width = Bar;
            thumb.spriteName = "ScrollbarThumb";
            bar.thumbObject = thumb;
            history.verticalScrollbar = bar;

            entry = body.AddUIComponent<UITextField>();
            entry.normalBgSprite = "TextFieldPanel";
            entry.hoveredBgSprite = "TextFieldPanelHovered";
            entry.selectionSprite = "EmptySprite";
            entry.selectionBackgroundColor = new Color32(0, 105, 210, 255);
            entry.padding = new RectOffset(6, 6, 5, 3);
            entry.textColor = new Color32(0, 0, 0, 255);
            entry.textScale = 0.85f;
            entry.maxLength = 1000;
            entry.horizontalAlignment = UIHorizontalAlignment.Left;
            entry.builtinKeyNavigation = true;
            entry.isInteractive = true;
            entry.canFocus = true;
            entry.readOnly = false;
            entry.submitOnFocusLost = false;   // clicking away must not send a half-written line
            entry.eventTextSubmitted += delegate { Send(); };

            permission = Button(body, 0f, 0f, 100f, "");
            permission.eventClick += delegate { PermissionClicked(); };
            note = Label(body, 0f, 0f, 100f);
            note.textScale = 0.7f;
            plan = Button(body, 0f, 0f, PlanWidth, "");
            plan.eventClick += delegate
            {
                Session s = SessionLoader.Current;
                if (s != null) s.Sketch.Hidden = !s.Sketch.Hidden;
            };

            grip = window.AddUIComponent<UIResizeHandle>();   // last, so that it lies above the rest
            grip.size = new Vector2(Grip, Grip);
            grip.backgroundSprite = "buttonresize";
            grip.edges = UIResizeHandle.ResizeEdge.Right | UIResizeHandle.ResizeEdge.Bottom;
            grip.tooltip = "Drag to resize";

            window.minimumSize = Smallest();
            window.maximumSize = screen;
            window.eventSizeChanged += delegate { Arrange(); Moved(); };
            window.eventPositionChanged += delegate { Moved(); };
            Arrange();
        }

        private Vector2 Smallest() { return new Vector2(Place.MinWidth, Place.MinHeight + Row + (stepList.isVisible ? StepsHeight : 0f)); }

        /// <summary>Gives every part its place for the size the window has now.</summary>
        private void Arrange()
        {
            float wide = window.width, high = window.height;
            handle.size = new Vector2(wide - Title, Title);
            title.width = wide - Title - Pad;
            fold.relativePosition = new Vector3(wide - Title, 4f);
            if (!body.isVisible) return;
            float inner = wide - 2 * Pad, y = high - Title - 3 * Row;
            body.size = new Vector2(wide, high - Title);
            float top = Pad + Row + (stepList.isVisible ? StepsHeight : 0f);
            strip.size = new Vector2(inner, 24f);
            unfold.relativePosition = new Vector3(inner - 24f, 0f);
            doing.width = inner - 36f;
            stepList.size = steps.size = new Vector2(inner - 12f, StepRows * StepRow);
            history.relativePosition = new Vector3(Pad, top);
            history.size = new Vector2(inner - Bar - 4f, y - top - Pad);
            transcript.width = history.width;
            bar.size = track.size = new Vector2(Bar, history.height);
            bar.relativePosition = new Vector3(wide - Pad - Bar, top);
            entry.size = new Vector2(inner, Row - 4f);
            entry.relativePosition = new Vector3(Pad, y);
            permission.width = inner;
            permission.relativePosition = new Vector3(Pad, y + Row);
            note.width = inner - Grip - (plan.isVisible ? PlanWidth + Pad : 0f);
            note.relativePosition = new Vector3(Pad, y + 2 * Row + 6f);
            plan.relativePosition = new Vector3(wide - Pad - PlanWidth - Grip, y + 2 * Row);
            grip.relativePosition = new Vector3(wide - Grip, high - Grip);
        }

        private void Moved()
        {
            place = new Place(window.relativePosition.x, window.relativePosition.y, window.width, body.isVisible ? window.height : place.Height);
            keepPlaceAt = Time.realtimeSinceStartup + 1f;   // once the player has let go, not at every pixel
        }

        private void Send()
        {
            Session s = SessionLoader.Current;
            if (s == null) return;
            CameraController c = ToolsModifierControl.cameraController;
            s.Chat.PlayerSays(entry.text, "looking-at=" + Text.N(c.m_targetPosition.x) + "," + Text.N(c.m_targetPosition.z) +
                " view-size=" + Text.N(c.m_targetSize) + " building=" + s.Permission.State);
            entry.text = "";
            reading.ToTheEnd();   // who writes wants to see what they wrote, and the answer
            entry.Focus();
        }

        private static void PermissionClicked()
        {
            Session s = SessionLoader.Current;
            if (s == null) return;
            if (s.Permission.State == PermissionState.Allowed) s.Permission.Revoke("stopped by you");
            else s.Permission.PlayerAllows(Time.realtimeSinceStartup);
        }

        private void Update()
        {
            Session s = SessionLoader.Current;
            if (s == null) return;
            s.Tick();
            if (Time.realtimeSinceStartup >= nextPresence)
            {
                nextPresence = Time.realtimeSinceStartup + 2f;
                claudeListening = Mailbox.ClaudeIsListening();
                s.Activity.Working(Mailbox.ClaudeIsWorking(), Time.realtimeSinceStartup);
            }
            if (keepPlaceAt >= 0f && Time.realtimeSinceStartup >= keepPlaceAt)
            {
                keepPlaceAt = -1f;
                Mailbox.Remember("chat-box", place.ToString());
            }
            string line = s.Activity.Line(Time.realtimeSinceStartup, claudeListening);
            title.text = body.isVisible ? "Claude" : "Claude: " + line;   // folded away, the title is all there is
            doing.text = line;
            strip.color = !claudeListening ? Away : s.Activity.Busy(Time.realtimeSinceStartup, true) ? Busy : Idle;
            if (stepList.isVisible && shownSteps != s.Activity.Version)
            {
                shownSteps = s.Activity.Version;
                steps.text = s.Activity.Steps((int)StepRows);
            }
            note.text = s.Permission.Note ?? "";
            if (plan.isVisible == s.Sketch.Empty)
            {
                plan.isVisible = !s.Sketch.Empty;
                Arrange();   // the note beside it takes the room that the button does not need
            }
            plan.text = s.Sketch.Hidden ? "Show plan" : "Hide plan";
            permission.isEnabled = s.Permission.State != PermissionState.SavingCheckpoint;
            permission.text = s.Permission.State == PermissionState.Allowed ? "Claude can build. Click to stop"
                : s.Permission.State == PermissionState.Locked ? "Claude can only look. Click to save and let it build"
                : "Saving a checkpoint first...";
            if (shownVersion != s.Chat.Version)
            {
                shownVersion = s.Chat.Version;
                transcript.text = s.Chat.Transcript;
            }
            // Asked every frame, because the label's height settles a frame after its text.
            float at = history.scrollPosition.y, wanted = reading.Position(at, history.height, transcript.height);
            if (Mathf.Abs(wanted - at) >= 1f) history.scrollPosition = new Vector2(0f, wanted);
            if (Input.GetKeyDown(KeyCode.Return) && (Input.GetKey(KeyCode.LeftControl) || Input.GetKey(KeyCode.RightControl)) && body.isVisible) entry.Focus();
        }

        private void OnDestroy() { if (window != null) Destroy(window.gameObject); }

        private static UILabel Label(UIComponent parent, float x, float y, float width)
        {
            UILabel l = parent.AddUIComponent<UILabel>();
            l.autoSize = false;
            l.processMarkup = false;   // text from outside is shown, never interpreted
            l.size = new Vector2(width, 18f);
            l.textScale = 0.85f;
            l.isInteractive = false;
            l.relativePosition = new Vector3(x, y);
            return l;
        }

        private static UIButton Button(UIComponent parent, float x, float y, float width, string text)
        {
            UIButton b = parent.AddUIComponent<UIButton>();
            b.size = new Vector2(width, 24f);
            b.relativePosition = new Vector3(x, y);
            b.normalBgSprite = "ButtonMenu";
            b.hoveredBgSprite = "ButtonMenuHovered";
            b.pressedBgSprite = "ButtonMenuPressed";
            b.disabledBgSprite = "ButtonMenuDisabled";
            b.textScale = 0.8f;
            b.text = text;
            b.canFocus = false;
            return b;
        }
    }
}
