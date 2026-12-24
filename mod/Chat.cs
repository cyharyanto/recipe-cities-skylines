using System;
using System.Collections.Generic;
using ColossalFramework.UI;
using UnityEngine;

namespace ClaudeBridge
{
    public enum Speaker { Player, Claude, Bridge }

    public class Message
    {
        public readonly Speaker Who;
        public readonly string Text;
        public readonly Question Asked;   // null when nothing can be clicked
        public Message(Speaker who, string text, Question asked) { Who = who; Text = text; Asked = asked; }
    }

    /// <summary>
    /// A question with answers to click. Only the newest one can be answered, and only once, so that a click never answers something
    /// the conversation has left behind. Writing an answer instead is always possible.
    /// </summary>
    public class Question
    {
        public const int Most = 6, Longest = 80;
        public readonly string Text;
        public readonly string[] Options;
        public readonly bool Several;
        private readonly bool[] ticked;
        public bool Open { get; private set; }
        public Action Answered;   // for a question of the mod itself: what the player's click does

        public Question(string text, string[] options, bool several)
        {
            Text = text;
            Options = options;
            Several = several;
            ticked = new bool[options.Length];
            Open = true;
        }

        /// <summary>Reads "one" or "many", the question and its answers, with tabs between them.</summary>
        public static Question Parse(string raw)
        {
            string[] w = raw.Split('\t');
            for (int i = 0; i < w.Length; i++) w[i] = w[i].Trim();
            if (w.Length < 4 || (w[0] != "one" && w[0] != "many") || w[1] == "") throw new Refusal("ask takes one or many, a question and at least two answers, with tabs between them");
            string[] options = new string[w.Length - 2];
            Array.Copy(w, 2, options, 0, options.Length);
            if (options.Length > Most) throw new Refusal("at most " + Most + " answers fit; the player can always write another");
            for (int i = 0; i < options.Length; i++)
            {
                if (options[i] == "" || options[i].Length > Longest) throw new Refusal("an answer has 1 to " + Longest + " characters: '" + options[i] + "'");
                if (Array.IndexOf(options, options[i]) != i) throw new Refusal("two answers are the same: '" + options[i] + "'");
            }
            return new Question(w[1].Replace("\\n", "\n"), options, w[0] == "many");
        }

        public bool Ticked(int i) { return ticked[i]; }

        /// <summary>With one answer to give, ticking it unticks the others.</summary>
        public void Tick(int i)
        {
            bool now = !ticked[i];
            if (!Several) Array.Clear(ticked, 0, ticked.Length);
            ticked[i] = now;
        }

        /// <summary>What is ticked, or null when nothing is.</summary>
        public string Answer
        {
            get
            {
                List<string> chosen = new List<string>();
                for (int i = 0; i < Options.Length; i++) if (ticked[i]) chosen.Add(Options[i]);
                return chosen.Count == 0 ? null : string.Join("; ", chosen.ToArray());
            }
        }

        public void Close() { Open = false; }
    }

    /// <summary>
    /// The conversation of one session. The player's lines are handed to the mailbox with what
    /// "here" means at that moment (where the camera looks), so "a park here" can be understood.
    /// </summary>
    public class Chat
    {
        private const int KeptMessages = 60;
        private readonly Mailbox mailbox;
        private readonly List<Message> messages = new List<Message>();
        private Question open;

        public Chat(Mailbox mailbox) { this.mailbox = mailbox; }
        public int Version { get; private set; }
        public IList<Message> Messages { get { return messages.AsReadOnly(); } }

        public void PlayerSays(string text, string context)
        {
            text = OneLine(text);
            if (text.Length == 0) return;
            string failure = mailbox.Post("player " + context, text);
            Add(Speaker.Player, text, null);
            if (failure != null) Add(Speaker.Bridge, "Not delivered: " + failure, null);
        }

        /// <summary>Sends what the player ticked, together with the question, so that the answer stands on its own.</summary>
        public void PlayerAnswers(Question q, string context)
        {
            string answer = q.Answer;
            if (!q.Open || answer == null) return;
            string failure = mailbox.Post("player " + context, "Answer to \"" + OneLine(q.Text) + "\": " + answer);
            if (failure != null)
            {
                Add(Speaker.Bridge, "Not delivered: " + failure + ". Your question is still open.", null);
                return;
            }
            q.Close();
            if (q.Answered != null) q.Answered();
            Add(Speaker.Player, answer, null);
        }

        /// <summary>Tells Claude about something the player did with the button rather than in words.</summary>
        public void GameSays(string text) { mailbox.Post("game", OneLine(text)); }

        public void ClaudeSays(string text) { Add(Speaker.Claude, text, null); }

        public void ClaudeAsks(Question q)
        {
            if (open != null) open.Close();
            open = q;
            Add(Speaker.Claude, q.Text, q);
        }

        private void Add(Speaker who, string text, Question asked)
        {
            messages.Add(new Message(who, text, asked));
            if (messages.Count > KeptMessages) messages.RemoveAt(0);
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

    /// <summary>One message as the player sees it: who speaks, by side, colour and name, then the text, then the answers to click while they are wanted.</summary>
    public class Card
    {
        private const float Edge = 7f, Name = 15f, Between = 4f, Aside = 36f;
        public readonly Message Message;
        private readonly UIPanel box;
        private readonly UILabel name, words;
        private readonly List<UIButton> answers = new List<UIButton>();
        private readonly List<UISprite> boxes = new List<UISprite>();
        private readonly UIButton send;

        public Card(UIComponent parent, Message message, Action<Question> answered)
        {
            Message = message;
            bool player = message.Who == Speaker.Player, claude = message.Who == Speaker.Claude;
            box = parent.AddUIComponent<UIPanel>();
            box.backgroundSprite = "GenericPanel";
            box.color = player ? new Color32(40, 90, 140, 255) : claude ? new Color32(70, 74, 80, 255) : new Color32(130, 60, 50, 255);
            box.isInteractive = false;
            name = Panel.Label(box, Edge, 5f, 100f);
            name.textScale = 0.7f;
            name.text = player ? "You" : claude ? "Claude" : "Problem";
            name.textColor = player ? new Color32(170, 215, 255, 255) : claude ? new Color32(255, 200, 110, 255) : new Color32(255, 210, 200, 255);
            words = Panel.Label(box, Edge, 5f + Name, 100f);
            words.wordWrap = true;
            words.autoHeight = true;
            words.text = message.Text;

            Question q = message.Asked;
            if (q == null || !q.Open) return;
            for (int i = 0; i < q.Options.Length; i++)
            {
                int which = i;
                UIButton b = Panel.Button(box, Edge, 0f, 100f, q.Options[i]);
                b.wordWrap = true;
                b.textHorizontalAlignment = UIHorizontalAlignment.Left;
                b.textPadding = new RectOffset(q.Several ? 30 : 10, 6, 4, 2);
                if (q.Several)
                {
                    UISprite tick = b.AddUIComponent<UISprite>();
                    tick.size = new Vector2(16f, 16f);
                    tick.isInteractive = false;
                    boxes.Add(tick);
                }
                b.eventClick += delegate
                {
                    q.Tick(which);
                    if (q.Several) ShowTicks();
                    else answered(q);
                };
                answers.Add(b);
            }
            if (!q.Several) return;
            send = Panel.Button(box, Edge, 0f, 120f, "Send answer");
            send.eventClick += delegate { answered(q); };
            ShowTicks();
        }

        private void ShowTicks()
        {
            for (int i = 0; i < boxes.Count; i++) boxes[i].spriteName = Message.Asked.Ticked(i) ? "ToggleBaseFocused" : "ToggleBase";
            send.isEnabled = Message.Asked.Answer != null;
        }

        /// <summary>Places the card at this height and says how high it is. Asked every frame, because a label knows its height a frame after its text.</summary>
        public float Arrange(float y, float width)
        {
            bool wanted = Message.Asked != null && Message.Asked.Open;
            float left = Message.Who == Speaker.Player ? Aside : 0f, wide = width - (Message.Who == Speaker.Bridge ? 0f : Aside), inner = wide - 2 * Edge;
            name.width = words.width = inner;
            float at = 5f + Name + words.height + Edge;
            for (int i = 0; i < answers.Count; i++)
            {
                UIButton b = answers[i];
                b.isVisible = wanted;
                if (!wanted) continue;
                int lines = Lines(b.text.Length, inner - b.textPadding.horizontal);
                b.size = new Vector2(inner, 10f + 16f * lines);
                b.relativePosition = new Vector3(Edge, at);
                if (i < boxes.Count) boxes[i].relativePosition = new Vector3(8f, (b.height - 16f) / 2f);
                at += b.height + Between;
            }
            if (send != null)
            {
                send.isVisible = wanted;
                send.relativePosition = new Vector3(Edge, at);
                if (wanted) at += send.height + Between;
            }
            box.size = new Vector2(wide, at);
            box.relativePosition = new Vector3(left, y);
            return at;
        }

        /// <summary>How many lines a button needs. Rather one too many than a cut-off answer.</summary>
        public static int Lines(int letters, float width) { return Math.Max(1, (int)Math.Ceiling(letters * 8.5 / Math.Max(40f, width))); }

        public void Remove()
        {
            box.parent.RemoveUIComponent(box);
            UnityEngine.Object.Destroy(box.gameObject);
        }
    }

    /// <summary>
    /// The player's side of the bridge, and the only code path that grants permission to build.
    /// It uses the game's own text field: while one has focus, the game itself ignores camera keys
    /// and shortcuts, so typing never drives the city.
    /// </summary>
    public class Panel : MonoBehaviour
    {
        private const float Gap = 8f, Pad = 8f, Row = 28f, Title = 32f, Bar = 12f, PlanWidth = 92f, ScreenWidth = 150f, Grip = 18f, StepRows = 6f, StepRow = 15f, StepsHeight = StepRows * StepRow + Pad;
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
        private UILabel title, note, doing, steps;
        private UIPanel strip, stepList, pages;
        private readonly List<Card> cards = new List<Card>();
        private UITextField entry;
        private UIButton permission, screenBack, plan, unfold;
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
            pages = history.AddUIComponent<UIPanel>();   // the game moves what lies directly in a scrolled panel, so the cards lie in this one
            pages.isInteractive = false;
            pages.relativePosition = Vector3.zero;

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
            screenBack = Button(body, 0f, 0f, ScreenWidth, "Take my screen back");
            screenBack.tooltip = "Claude may move the camera, open windows and take pictures. Click to end that. Whether it may build stays as it is.";
            screenBack.isVisible = false;
            screenBack.eventClick += delegate
            {
                Session s = SessionLoader.Current;
                if (s != null) s.Permission.TakeScreenBack();
            };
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
            bar.size = track.size = new Vector2(Bar, history.height);
            bar.relativePosition = new Vector3(wide - Pad - Bar, top);
            entry.size = new Vector2(inner, Row - 4f);
            entry.relativePosition = new Vector3(Pad, y);
            permission.width = inner - (screenBack.isVisible ? ScreenWidth + Pad : 0f);
            screenBack.relativePosition = new Vector3(wide - Pad - ScreenWidth, y + Row);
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
            s.Chat.PlayerSays(entry.text, Here(s));
            entry.text = "";
            reading.ToTheEnd();   // who writes wants to see what they wrote, and the answer
            entry.Focus();
        }

        private void Answered(Question q)
        {
            Session s = SessionLoader.Current;
            if (s == null) return;
            s.Chat.PlayerAnswers(q, Here(s));
            reading.ToTheEnd();
        }

        private static string Here(Session s)
        {
            CameraController c = ToolsModifierControl.cameraController;
            return "looking-at=" + Text.N(c.m_targetPosition.x) + "," + Text.N(c.m_targetPosition.z) + " view-size=" + Text.N(c.m_targetSize) + " building=" + s.Permission.State;
        }

        /// <summary>Makes the cards match the conversation: old ones leave at the top, new ones come at the end.</summary>
        private void Follow(IList<Message> messages)
        {
            while (cards.Count > 0 && !messages.Contains(cards[0].Message))
            {
                cards[0].Remove();
                cards.RemoveAt(0);
            }
            for (int i = cards.Count; i < messages.Count; i++) cards.Add(new Card(pages, messages[i], Answered));
        }

        private void Stack()
        {
            float y = 0f;
            foreach (Card card in cards) y += card.Arrange(y, history.width) + Gap;
            pages.size = new Vector2(history.width, Math.Max(0f, y - Gap));
        }

        private static void PermissionClicked()
        {
            Session s = SessionLoader.Current;
            if (s == null) return;
            if (s.Permission.State == PermissionState.Allowed) s.StoppedByPlayer();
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
            if (screenBack.isVisible != s.Permission.Screen)
            {
                screenBack.isVisible = s.Permission.Screen;
                Arrange();
            }
            permission.isEnabled = s.Permission.State != PermissionState.SavingCheckpoint;
            bool narrow = permission.width < 340f;   // beside the other button, or in a small box
            permission.text = s.Permission.State == PermissionState.Allowed ? (permission.width < 220f ? "Stop Claude" : "Claude can build. Click to stop")
                : s.Permission.State == PermissionState.Locked ? (narrow ? "Let Claude build" : "Claude can only look. Click to save and let it build")
                : "Saving a checkpoint first...";
            if (shownVersion != s.Chat.Version)
            {
                shownVersion = s.Chat.Version;
                Follow(s.Chat.Messages);
            }
            if (body.isVisible) Stack();
            // Asked every frame, because the cards' height settles a frame after their text.
            float at = history.scrollPosition.y, wanted = reading.Position(at, history.height, pages.height);
            if (Mathf.Abs(wanted - at) >= 1f) history.scrollPosition = new Vector2(0f, wanted);
            if (Input.GetKeyDown(KeyCode.Return) && (Input.GetKey(KeyCode.LeftControl) || Input.GetKey(KeyCode.RightControl)) && body.isVisible) entry.Focus();
        }

        private void OnDestroy() { if (window != null) Destroy(window.gameObject); }

        internal static UILabel Label(UIComponent parent, float x, float y, float width)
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

        internal static UIButton Button(UIComponent parent, float x, float y, float width, string text)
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
