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

    /// <summary>
    /// The player's side of the bridge, and the only code path that grants permission to build.
    /// It uses the game's own text field: while one has focus, the game itself ignores camera keys
    /// and shortcuts, so typing never drives the city.
    /// </summary>
    public class Panel : MonoBehaviour
    {
        private const float Width = 420f, Height = 300f, Pad = 8f, Row = 28f, Title = 32f;
        private UIPanel window, body;
        private UILabel title, transcript, note;
        private UITextField entry;
        private UIButton permission, plan;
        private int shownVersion = -1;
        private bool claudeListening;
        private float nextPresence;

        private void Start()
        {
            window = (UIPanel)UIView.GetAView().AddUIComponent(typeof(UIPanel));
            window.name = "ClaudeChat";
            window.backgroundSprite = "MenuPanel2";
            window.size = new Vector2(Width, Height);
            window.relativePosition = new Vector3(10f, 70f);

            UIDragHandle handle = window.AddUIComponent<UIDragHandle>();
            handle.size = new Vector2(Width - Title, Title);
            handle.relativePosition = Vector3.zero;
            handle.target = window;
            title = Label(window, Pad, 9f, Width - Title - Pad);

            UIButton fold = Button(window, Width - Title, 4f, 24f, "-");
            fold.eventClick += delegate
            {
                body.isVisible = !body.isVisible;
                window.height = body.isVisible ? Height : Title;
                fold.text = body.isVisible ? "-" : "+";
            };

            body = window.AddUIComponent<UIPanel>();
            body.size = new Vector2(Width, Height - Title);
            body.relativePosition = new Vector3(0f, Title);

            UIPanel history = body.AddUIComponent<UIPanel>();
            history.size = new Vector2(Width - 2 * Pad, Height - Title - 3 * Row - 2 * Pad);
            history.relativePosition = new Vector3(Pad, Pad);
            history.clipChildren = true;
            transcript = Label(history, 0f, 0f, history.width);
            transcript.wordWrap = true;
            transcript.autoHeight = true;

            float y = Height - Title - 3 * Row;
            entry = body.AddUIComponent<UITextField>();
            entry.size = new Vector2(Width - 2 * Pad, Row - 4f);
            entry.relativePosition = new Vector3(Pad, y);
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

            permission = Button(body, Pad, y + Row, Width - 2 * Pad, "");
            permission.eventClick += delegate { PermissionClicked(); };
            const float planWidth = 92f;
            note = Label(body, Pad, y + 2 * Row + 6f, Width - 3 * Pad - planWidth);
            note.textScale = 0.7f;
            plan = Button(body, Width - Pad - planWidth, y + 2 * Row, planWidth, "");
            plan.eventClick += delegate
            {
                Session s = SessionLoader.Current;
                if (s != null) s.Sketch.Hidden = !s.Sketch.Hidden;
            };
        }

        private void Send()
        {
            Session s = SessionLoader.Current;
            if (s == null) return;
            CameraController c = ToolsModifierControl.cameraController;
            s.Chat.PlayerSays(entry.text, "looking-at=" + Text.N(c.m_targetPosition.x) + "," + Text.N(c.m_targetPosition.z) +
                " view-size=" + Text.N(c.m_targetSize) + " building=" + s.Permission.State);
            entry.text = "";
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
            }
            title.text = claudeListening ? "Claude" : "Claude (away: messages wait until it is back)";
            note.text = s.Permission.Note ?? "";
            plan.isVisible = !s.Sketch.Empty;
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
            // The newest line stays at the bottom edge; the label's height settles a frame after its text.
            transcript.relativePosition = new Vector3(0f, Mathf.Min(0f, transcript.parent.height - transcript.height));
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
