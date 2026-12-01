import { useEffect, useMemo, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  BarChart3,
  Bell,
  BookOpen,
  Check,
  CheckCircle2,
  CheckSquare,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  CircleHelp,
  Clock3,
  FileText,
  Heart,
  Home,
  Layers3,
  LoaderCircle,
  LogOut,
  Menu,
  Pencil,
  Plus,
  ShieldCheck,
  Search,
  Settings2,
  Sparkles,
  Trash2,
  TrendingUp,
  UploadCloud,
  UserMinus,
  UserRoundPlus,
  UsersRound,
  X,
} from "lucide-react";
import { api } from "./lib/api";
import { resetData } from "./mocks/data";
import FriendProfile from "./components/FriendProfile";
import "./studio-theme.css";

const nav = [
  ["dashboard", "Головна", Home],
  ["tests", "Мої тести", BookOpen],
  ["friends", "Друзі", UsersRound],
  ["history", "Історія", BarChart3],
];
const questionTypeLabel = {
  single: "Один вибір",
  multiple: "Кілька виборів",
  matching: "Зіставлення",
  mixed: "Комбінований",
};
const date = (value) =>
  new Intl.DateTimeFormat("uk-UA", { day: "numeric", month: "short" }).format(
    new Date(value),
  );
const longDate = (value) =>
  new Intl.DateTimeFormat("uk-UA", {
    day: "numeric",
    month: "long",
    year: "numeric",
  }).format(new Date(value));
function Avatar({ initials, tone = "blue", small = false }) {
  return (
    <span className={`avatar ${tone} ${small ? "small" : ""}`}>{initials}</span>
  );
}
function Button({ children, icon: Icon, variant = "primary", ...props }) {
  return (
    <button className={`btn ${variant}`} {...props}>
      {Icon && <Icon size={18} />} {children}
    </button>
  );
}
function Empty({ title, text, action }) {
  return (
    <div className="empty">
      <span>
        <BookOpen size={27} />
      </span>
      <h3>{title}</h3>
      <p>{text}</p>
      {action}
    </div>
  );
}
function TestCard({ test, onStart, onFavorite, onEdit, onDelete, own }) {
  return (
    <article className="test-card">
      <div className={`test-art ${test.accent}`}>
        <span className="art-circle circle-one" />
        <span className="art-circle circle-two" />
        <span className="art-symbol">
          <Layers3 size={29} />
        </span>
        <button
          className={`heart ${test.favorite ? "active" : ""}`}
          onClick={() => onFavorite(test.id)}
          aria-label={test.favorite ? "Прибрати з вибраного" : "У вибране"}
        >
          <Heart size={19} fill={test.favorite ? "currentColor" : "none"} />
        </button>
      </div>
      <div className="test-body">
        <div className="test-kicker">
          {test.subject}
          <span /> {test.difficulty}
          <span /> {questionTypeLabel[test.questionType] || "Один вибір"}
        </div>
        <h3>{test.title}</h3>
        <p>{test.description}</p>
        <div className="test-meta">
          <span>
            <CircleHelp size={15} /> {test.questionCount} питань
          </span>
          <span>
            <Clock3 size={15} /> ~{test.duration} хв
          </span>
        </div>
        <div className="test-footer">
          <div className="owner">
            <Avatar
              initials={
                own
                  ? "ДС"
                  : test.ownerName
                      .split(" ")
                      .map((s) => s[0])
                      .join("")
              }
              tone={test.accent}
              small
            />
            {test.ownerName}
          </div>
          <div className="card-actions">
            {own && (
              <>
                <button title="Редагувати тест" onClick={() => onEdit(test)}>
                  <Pencil size={17} />
                </button>
                <button title="Видалити" onClick={() => onDelete(test)}>
                  <Trash2 size={17} />
                </button>
              </>
            )}
            <button className="play" onClick={() => onStart(test)}>
              Почати <ArrowRight size={16} />
            </button>
          </div>
        </div>
      </div>
    </article>
  );
}
function AccountProfile({ data, go }) {
  const account = window.__FORMA_ACCOUNT__;
  const sessions = window.__FORMA_SESSIONS__;
  const ownTests = data.tests.filter((test) => String(test.ownerId) === String(account.id)).length;
  return (
    <section className="account-profile">
      <div className="page-head">
        <div>
          <span className="eyebrow">ВАШ ПРОСТІР У FORMA</span>
          <h1>Мій профіль</h1>
          <p>Навчання й безпека акаунта в одному місці.</p>
        </div>
      </div>
      <div className="account-hero">
        <Avatar initials={data.user.initials} />
        <div>
          <h2>{data.user.name}</h2>
          <p>{account.email}</p>
        </div>
        <span className="account-role">{account.role === "admin" ? "Адміністратор" : "Користувач"}</span>
      </div>
      <div className="account-card account-personal">
        <div className="account-personal-head">
          <div>
            <span className="account-card-label">ВАШІ ДАНІ</span>
            <h3>Особистий профіль</h3>
          </div>
          <a className="account-action" href="/account/settings">Редагувати профіль <ArrowRight size={17} /></a>
        </div>
        <div className="account-personal-grid">
          <div><span>Логін для входу</span><strong>{account.username || "Ще не створено"}</strong></div>
          <div><span>Дата народження</span><strong>{account.birth_date ? new Date(`${account.birth_date}T00:00:00`).toLocaleDateString("uk-UA") : "Не вказано"}</strong></div>
          <div className="account-bio"><span>Про себе</span><strong>{account.bio || "Можете додати кілька слів про себе"}</strong></div>
        </div>
      </div>
      <div className="account-grid">
        <div className="account-card">
          <span className="account-card-label">НАВЧАННЯ</span>
          <h3>Мій прогрес</h3>
          <div className="account-metrics">
            <div><strong>{ownTests}</strong><span>моїх тестів</span></div>
            <div><strong>{data.attempts.length}</strong><span>проходжень</span></div>
          </div>
          <button className="account-action" onClick={() => go("tests")}>Переглянути тести <ArrowRight size={17} /></button>
        </div>
        <div className="account-card">
          <span className="account-card-label"><ShieldCheck size={15} /> БЕЗПЕКА</span>
          <h3>Захист акаунта</h3>
          <div className="account-status"><span>Електронна пошта</span><strong>{account.active ? "Підтверджена" : "Очікує підтвердження"}</strong></div>
          <div className="account-status"><span>Двофакторний вхід</span><strong>{account.totp_enabled ? "Увімкнено" : "Вимкнено"}</strong></div>
          <div className="account-status"><span>Підключення Google-акаунта</span><strong>{account.google_connected ? "Підключено" : "Не підключено"}</strong></div>
          <div className="account-links">
            {!account.totp_enabled && <a className="account-action" href="/2fa/setup">Налаштувати 2FA <ArrowRight size={17} /></a>}
            {account.totp_enabled && <a className="account-action" href="/2fa/disable">Керувати 2FA <ArrowRight size={17} /></a>}
            {account.has_password && <form action="/forgot" method="post"><input type="hidden" name="csrf" value={window.__FORMA_CSRF__} /><button className="account-action" type="submit">Змінити пароль через email <ArrowRight size={17} /></button></form>}
            {!account.google_connected && account.google_available && <a className="account-action" href="/google/link/start">Підключити Google-акаунт <ArrowRight size={17} /></a>}
          </div>
          {!account.google_connected && !account.google_available && <p className="account-hint">Підключення Google стане доступним після налаштування Google OAuth.</p>}
        </div>
      </div>
      <div className="account-card account-sessions">
        <div className="account-sessions-head">
          <div>
            <span className="account-card-label"><ShieldCheck size={15} /> КОНТРОЛЬ ДОСТУПУ</span>
            <h3>Активні сеанси</h3>
            <p>Браузери, у яких зараз відкритий ваш акаунт.</p>
          </div>
          <span className="account-session-count">{sessions?.length ?? "—"}</span>
        </div>
        {sessions === null && <p className="account-session-error" role="alert">Сервер облікових записів ще працює зі старою версією. Перезапустіть backend, потім натисніть «Оновити список».</p>}
        {new URLSearchParams(window.location.search).get("sessions") === "revoked" && <p className="account-session-notice" role="status">Інші сеанси завершено. Поточний браузер залишився в акаунті.</p>}
        <div className="account-session-list">
          {(sessions ?? []).map((item, index) => (
            <div className="account-session" key={`${item.created_at}-${index}`}>
              <div className="account-session-icon"><ShieldCheck size={20} /></div>
              <div className="account-session-info">
                <div className="account-session-title"><strong>{item.device}</strong>{item.current && <span className="account-session-current">Цей пристрій</span>}</div>
                <p>{item.local_pc_ip ? "IP ПК" : item.ip === "127.0.0.1" || item.ip === "::1" ? "Локальна адреса" : "IP"}: {item.display_ip ?? item.ip} · Вхід: {new Date(item.created_at * 1000).toLocaleString("uk-UA")}</p>
                <small>Остання активність: {new Date(item.last_seen_at * 1000).toLocaleString("uk-UA")}</small>
              </div>
            </div>
          ))}
        </div>
        <div className="account-sessions-actions">
          <button type="button" onClick={() => window.location.reload()}>Оновити список</button>
          <form action="/sessions/revoke-others" method="post">
            <input type="hidden" name="csrf" value={window.__FORMA_CSRF__} />
            <button type="submit" disabled={!sessions || sessions.length < 2}>Завершити інші сеанси</button>
          </form>
        </div>
        <p className="account-hint">Для локальних сеансів показано IPv4-адресу ПК на активному мережевому маршруті. Адреса з’єднання 127.0.0.1 залишається у журналі сервера.</p>
      </div>
      <div className="account-card account-recent">
        <span className="account-card-label">БЕЗПЕКА АКАУНТА</span>
        <h3>Останні події</h3>
        {(window.__FORMA_EVENTS__ ?? []).length ? (
          <ul>
            {window.__FORMA_EVENTS__.map((event, index) => (
              <li key={`${event.at}-${index}`}>
                <span>{event.event}</span>
                <small>{new Date(event.at * 1000).toLocaleString("uk-UA")}{event.ip ? ` · ${event.ip}` : ""}</small>
              </li>
            ))}
          </ul>
        ) : <p>Подій поки немає.</p>}
      </div>
      <form className="account-logout" action="/logout" method="post">
        <input type="hidden" name="csrf" value={window.__FORMA_CSRF__} />
        <button type="submit"><LogOut size={17} /> Вийти з акаунта</button>
      </form>
    </section>
  );
}
function Dashboard({ data, go, cardProps }) {
  const last = data.attempts[0];
  return (
    <>
      <div className="welcome">
        <div>
          <span className="eyebrow">ВАШ ПРОСТІР ДЛЯ НАВЧАННЯ</span>
          <h1>
            Привіт, {data.user.name.split(" ")[0]} <span>✳</span>
          </h1>
          <p>Сьогодні хороший день, щоб дізнатися щось нове.</p>
        </div>
        <span className="today">
          <i /> {longDate(new Date())}
        </span>
      </div>
      <div className="hero">
        <div className="hero-text">
          <span className="hero-label">
            <Sparkles size={16} /> РОЗУМНЕ НАВЧАННЯ
          </span>
          <h2>
            Нові знання
            <br />
            починаються тут.
          </h2>
          <p>
            Створіть тест із власного матеріалу та перевірте, що вже знаєте.
          </p>
          <Button variant="white" icon={Plus} onClick={() => go("create")}>
            Створити тест
          </Button>
        </div>
        <div className="hero-art" aria-hidden="true">
          <div className="orbit orbit-a" />
          <div className="orbit orbit-b" />
          <div className="float float-a">
            <span>01</span>
            <Check size={22} />
          </div>
          <div className="float float-b">
            <span>?</span>
            <i />
          </div>
          <div className="float float-c">
            <span>А</span>
            <span>Б</span>
            <span>В</span>
          </div>
          <b>✦</b>
        </div>
      </div>
      <div className="stats">
        <div className="stat">
          <span className="stat-icon violet">
            <TrendingUp size={23} />
          </span>
          <div>
            <span>Середній результат</span>
            <strong>{data.average}%</strong>
            <small>за всіма завершеними спробами</small>
          </div>
        </div>
        <div className="stat">
          <span className="stat-icon blue">
            <BookOpen size={23} />
          </span>
          <div>
            <span>Мої тести</span>
            <strong>{data.ownCount}</strong>
            <small>створено вами</small>
          </div>
        </div>
        <div className="stat">
          <span className="stat-icon peach">
            <CheckCircle2 size={23} />
          </span>
          <div>
            <span>Пройдено тестів</span>
            <strong>{data.attempts.length}</strong>
            <small>усі завершені спроби</small>
          </div>
        </div>
      </div>
      <div className="dash-bottom">
        <div>
          <div className="section-title">
            <div>
              <span className="eyebrow">ДЛЯ ВАС</span>
              <h2>Нещодавні тести</h2>
            </div>
            <button className="link" onClick={() => go("tests")}>
              Переглянути всі <ArrowRight size={17} />
            </button>
          </div>
          <div className="test-grid">
            {data.tests.slice(0, 3).map((t) => (
              <TestCard
                key={t.id}
                test={t}
                own={t.ownerId === data.user.id}
                {...cardProps}
              />
            ))}
          </div>
        </div>
        <aside className="activity">
          <span className="eyebrow">ВАША АКТИВНІСТЬ</span>
          <span className="activity-icon">
            <BarChart3 size={21} />
          </span>
          <h3>Тримайте темп</h3>
          <p>Навчання маленькими кроками дає великий результат.</p>
          <div className="chart">
            {data.attempts
              .slice(0, 5)
              .reverse()
              .map((a, i) => (
                <div key={a.id}>
                  <span
                    className={i === 4 ? "selected" : ""}
                    style={{ height: `${Math.max(22, a.score)}%` }}
                  />
                  <small>{date(a.completedAt)}</small>
                </div>
              ))}
          </div>
          <div className="last-score">
            <span>Останній результат</span>
            <strong>{last?.score || 0}%</strong>
            <small>
              {last?.testTitle || data.tests.find((t) => t.id === last?.testId)?.title ||
                "Ще немає проходжень"}
            </small>
          </div>
          <button className="link" onClick={() => go("history")}>
            Історія проходжень <ArrowRight size={17} />
          </button>
        </aside>
      </div>
    </>
  );
}
function Tests({ data, tab, setTab, search, setSearch, go, cardProps }) {
  const list = useMemo(
    () =>
      data.tests
        .filter((t) =>
          tab === "own"
            ? t.ownerId === data.user.id
            : tab === "friends"
              ? t.ownerId !== data.user.id
              : t.favorite,
        )
        .filter((t) =>
          `${t.title} ${t.subject} ${t.ownerName}`
            .toLowerCase()
            .includes(search.toLowerCase()),
        ),
    [data, tab, search],
  );
  return (
    <>
      <div className="page-head">
        <div>
          <span className="eyebrow">ВАША БІБЛІОТЕКА</span>
          <h1>Тести</h1>
          <p>Усе для навчання в одному місці.</p>
        </div>
        <Button icon={Plus} onClick={() => go("create")}>
          Створити тест
        </Button>
      </div>
      <div className="library">
        <div className="toolbar">
          <div className="tabs">
            {[
              ["own", "Мої тести"],
              ["friends", "Тести друзів"],
              ["favorites", "Вибране"],
            ].map(([id, label]) => (
              <button
                key={id}
                className={tab === id ? "active" : ""}
                onClick={() => setTab(id)}
              >
                {label}
                {id === "favorites" && <span>{data.favoritesCount}</span>}
              </button>
            ))}
          </div>
          <label className="search">
            <Search size={18} />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Пошук тестів"
            />
          </label>
        </div>
        {list.length ? (
          <div className="test-grid library-grid">
            {list.map((t) => (
              <TestCard
                key={t.id}
                test={t}
                own={t.ownerId === data.user.id}
                {...cardProps}
              />
            ))}
          </div>
        ) : (
          <Empty
            title="Тестів поки немає"
            text={
              search
                ? "Спробуйте інший пошуковий запит."
                : tab === "favorites"
                  ? "Позначте тест серцем, щоб знайти його тут."
                  : "Створіть перший тест із навчального матеріалу."
            }
            action={
              !search &&
              tab === "own" && (
                <Button icon={Plus} onClick={() => go("create")}>
                  Створити тест
                </Button>
              )
            }
          />
        )}
      </div>
    </>
  );
}
function Create({ data, onCreate, onPreview, go, busy }) {
  const [creatorRole, setCreatorRole] = useState("student");
  const [form, setForm] = useState({
    title: "",
    subject: "",
    material: "",
    difficulty: "Адаптивна",
    questionType: "single",
    questionCount: 5,
  });
  const [errors, setErrors] = useState({});
  const [draft, setDraft] = useState(null);
  const [draftWarnings, setDraftWarnings] = useState([]);
  const [loading, setLoading] = useState(null);
  const [sourceInfo, setSourceInfo] = useState(null);
  const update = (k, v) => {
    setForm({ ...form, [k]: v });
    if (k === "material") setSourceInfo(null);
    setDraft(null);
    setDraftWarnings([]);
    setErrors({ ...errors, [k]: "" });
  };
  const predicted =
    data.average >= 80
      ? "складний"
      : data.average >= 60
        ? "середній"
        : "легкий";
  const submit = async (e) => {
    e.preventDefault();
    const err = {};
    if (!form.title.trim()) err.title = "Укажіть назву тесту.";
    if (form.material.trim().length < 40)
      err.material = "Додайте щонайменше 40 символів.";
    if (draft && draft.some((q) => !q.text.trim() || q.options.some((option) => !option.trim()) || new Set(q.options.map((option) => option.trim().toLowerCase())).size !== 4))
      err.draft = "Заповніть кожне питання чотирма різними варіантами.";
    if (draft && draft.some((q) => q.type === "multiple" && (!Array.isArray(q.correct) || q.correct.length < 2 || q.correct.length > 3)))
      err.draft = "Для питань із кількома виборами позначте 2 або 3 правильні варіанти.";
    if (draft && draft.some((q) => q.type === "matching" && (!Array.isArray(q.targets) || q.targets.some((target) => !target.trim()) || new Set(q.correct).size !== 4)))
      err.draft = "Для зіставлення заповніть 4 пари без повторів.";
    if (draft && draftWarnings.some(Boolean))
      err.draft = "Перевірте й виправте позначені питання перед збереженням.";
    setErrors(err);
    if (Object.keys(err).length) return;
    if (import.meta.env.VITE_USE_MOCKS === "1") {
      onCreate({ ...form, creatorRole });
    } else if (draft) {
      onCreate({ ...form, questions: draft, creatorRole });
    } else if (creatorRole === "student") {
      setLoading("quiz");
      try {
        await onCreate({ ...form, creatorRole });
      } finally {
        setLoading(null);
      }
    } else {
      setLoading("quiz");
      try {
        const preview = await onPreview(form);
        if (preview) {
          setDraft(preview.questions);
          setDraftWarnings(preview.warnings || []);
        }
      } finally {
        setLoading(null);
      }
    }
  };
  const editDraft = (index, patch) => {
    setDraft(draft.map((question, position) => position === index ? { ...question, ...patch } : question));
    setDraftWarnings(draftWarnings.map((warning, position) => position === index ? null : warning));
    setErrors({ ...errors, draft: "" });
  };
  const regenerate = async () => {
    setLoading("quiz");
    try {
      const preview = await onPreview(form);
      if (preview) {
        setDraft(preview.questions);
        setDraftWarnings(preview.warnings || []);
        setErrors({ ...errors, draft: "" });
      }
    } finally {
      setLoading(null);
    }
  };
  const upload = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    const isPdf = file.name.toLowerCase().endsWith(".pdf");
    const isTxt = file.name.toLowerCase().endsWith(".txt");
    if ((!isPdf && !isTxt) || file.size > (isPdf ? 8 * 1024 * 1024 : 2 * 1024 * 1024)) {
      setErrors({ ...errors, material: "Оберіть TXT до 2 МБ або PDF до 8 МБ." });
      return;
    }
    if (!isPdf) {
      update("material", await file.text());
      setSourceInfo(`${file.name} · текстовий файл`);
      return;
    }
    if (import.meta.env.VITE_USE_MOCKS === "1") {
      setErrors({ ...errors, material: "Імпорт PDF доступний із запущеним сервером." });
      return;
    }
    setLoading("pdf");
    try {
      const encoded = await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result).split(",")[1]);
        reader.onerror = () => reject(new Error("Не вдалося прочитати PDF-файл."));
        reader.readAsDataURL(file);
      });
      const extracted = await api.importPdf(encoded);
      update("material", extracted.material);
      setSourceInfo(`${file.name} · ${extracted.pages} стор. ${extracted.truncated ? "· текст скорочено до 100 000 символів" : ""}`);
    } catch (error) {
      setErrors({ ...errors, material: error.message });
    } finally {
      setLoading(null);
    }
  };
  return (
    <>
      <div className="page-head">
        <div>
          <button className="back" onClick={() => go("tests")}>
            <ArrowLeft size={16} /> До тестів
          </button>
          <h1>Новий тест</h1>
          <p>Перетворіть свій матеріал на коротку перевірку знань.</p>
        </div>
        <span className="step">{creatorRole === "student" ? "Створення для учня" : `Крок ${draft ? "2" : "1"} із 2`}</span>
      </div>
      <form className="create-layout" onSubmit={submit}>
        <div className="form-card">
          <div className="form-head">
            <span>
              <FileText size={22} />
            </span>
            <div>
              <h2>Основна інформація</h2>
              <p>Почнімо з вибору режиму та теми вашого тесту.</p>
            </div>
          </div>
          <div className="creator-role-section">
            <span className="creator-role-title">Хто створює тест?</span>
            <div className="creator-role-cards">
              <button
                type="button"
                className={`creator-role-btn ${creatorRole === "student" ? "active" : ""}`}
                onClick={() => { setCreatorRole("student"); setDraft(null); }}
              >
                <div className="role-btn-top">
                  <span className="role-icon">🎓</span>
                  <strong>Учень (самоперевірка)</strong>
                </div>
                <p>Тест створюється одразу без показу відповідей, щоб ви могли перевірити себе. Відредагувати питання можна пізніше в «Мої тести».</p>
              </button>
              <button
                type="button"
                className={`creator-role-btn ${creatorRole === "teacher" ? "active" : ""}`}
                onClick={() => setCreatorRole("teacher")}
              >
                <div className="role-btn-top">
                  <span className="role-icon">👨‍🏫</span>
                  <strong>Вчитель (з перевіркою)</strong>
                </div>
                <p>Відкриється чернетка для попереднього перегляду: можна перевірити та змінити запитання, варіанти й правильні відповіді перед збереженням.</p>
              </button>
            </div>
          </div>
          <label className="field">
            <span>
              Назва тесту <em>*</em>
            </span>
            <input
              value={form.title}
              onChange={(e) => update("title", e.target.value)}
              placeholder="Наприклад, Основи баз даних"
              maxLength="80"
            />
            {errors.title && (
              <small className="error-text">{errors.title}</small>
            )}
          </label>
          <label className="field">
            <span>Предмет</span>
            <input
              value={form.subject}
              onChange={(e) => update("subject", e.target.value)}
              placeholder="Наприклад, Інформатика"
            />
          </label>
          <label className="field">
            <span>
              Навчальний матеріал <em>*</em>
            </span>
            <textarea
              rows="8"
              value={form.material}
              onChange={(e) => update("material", e.target.value)}
              placeholder="Вставте конспект, уривок лекції або текст, за яким потрібно створити запитання..."
            />
            <div className="field-foot">
              <small className={errors.material ? "error-text" : ""}>
                {errors.material ||
                  "Мінімум 40 символів. ШІ створить запитання на основі цього матеріалу."}
              </small>
              <small>{form.material.length} символів</small>
            </div>
          </label>
          {sourceInfo && <p className="source-info"><CheckCircle2 size={16} /> {sourceInfo}</p>}
          <label className="upload">
            <UploadCloud size={20} />
            <span>
              Завантажити файл <small>TXT до 2 МБ · PDF до 8 МБ</small>
            </span>
            <input type="file" accept=".txt,.pdf,text/plain,application/pdf" onChange={upload} />
          </label>
        </div>
        <div className="form-card">
          <div className="form-head">
            <span className="blue">
              <Settings2 size={22} />
            </span>
            <div>
              <h2>Налаштування</h2>
              <p>Виберіть складність і кількість запитань.</p>
            </div>
          </div>
          <div className="two-fields">
            <label className="field">
              <span>Складність</span>
              <div className="select">
                <select
                  value={form.difficulty}
                  onChange={(e) => update("difficulty", e.target.value)}
                >
                  {["Адаптивна", "Легкий", "Середній", "Складний"].map((v) => (
                    <option key={v}>{v}</option>
                  ))}
                </select>
                <ChevronDown size={18} />
              </div>
            </label>
            <label className="field">
              <span>Кількість питань</span>
              <div className="select">
                <select
                  value={form.questionCount}
                  onChange={(e) => update("questionCount", e.target.value)}
                >
                  {[3, 5, 8, 10, 15, 20].map((v) => (
                    <option key={v}>{v}</option>
                  ))}
                </select>
                <ChevronDown size={18} />
              </div>
            </label>
          </div>
          <label className="field">
            <span>Формат питань</span>
            <div className="select">
              <select value={form.questionType} onChange={(e) => update("questionType", e.target.value)}>
                <option value="single">Одна правильна відповідь</option>
                <option value="multiple">Кілька правильних відповідей</option>
                <option value="matching">Зіставлення пар</option>
                <option value="mixed">Комбінований тест</option>
              </select>
              <ChevronDown size={18} />
            </div>
            <small>У комбінованому тесті чергуються всі три формати.</small>
          </label>
          <div className="adaptive">
            <Sparkles size={20} />
            <p>
              <strong>Адаптивна складність</strong>
              <br />
              За середнім результатом {data.average}% система запропонує{" "}
              {predicted} рівень.
            </p>
          </div>
          {data.generationReady === false && (
            <p className="error-text">
              {data.generationProvider === "ollama"
                ? "Локальна модель ще не готова. Встановіть Ollama та виконайте: ollama pull qwen3:4b"
                : "Генерація ШІ ще не налаштована. Додайте OPENAI_API_KEY до backend/.env і перезапустіть сервер."}
            </p>
          )}
        </div>
        {draft && (
          <div className="form-card create-preview">
            <div className="form-head">
              <span className="blue"><Sparkles size={22} /></span>
              <div>
                <h2>Перевірте запитання</h2>
                <p>ШІ може помилятися. Перевірте формулювання, усі правильні відповіді та відповідності пар.</p>
              </div>
            </div>
            <Button variant="ghost" type="button" onClick={regenerate} disabled={busy}>
              Згенерувати заново
            </Button>
            {draft.map((question, index) => (
              <div className="draft-question" key={index}>
                {draftWarnings[index] && (
                  <div className="draft-warning" role="alert">
                    <span>{draftWarnings[index]}</span>
                    <button
                      type="button"
                      className="draft-warning-dismiss"
                      onClick={() => setDraftWarnings(draftWarnings.map((w, pos) => pos === index ? null : w))}
                    >
                      Зрозуміло
                    </button>
                  </div>
                )}
                <label className="field">
                  <span>Питання {index + 1} · {question.type === "multiple" ? "Кілька відповідей" : question.type === "matching" ? "Зіставлення" : "Одна відповідь"}</span>
                  <input value={question.text} onChange={(e) => editDraft(index, { text: e.target.value })} />
                </label>
                {question.type === "matching" ? (
                  <div className="draft-matching-editor">
                    <div className="draft-matching-targets-panel">
                      <span className="draft-section-title">Описи (праві варіанти):</span>
                      <div className="draft-targets-list">
                        {question.targets.map((target, targetIndex) => (
                          <div className="draft-target-row" key={targetIndex}>
                            <span className="draft-target-letter">{String.fromCharCode(65 + targetIndex)}</span>
                            <input
                              value={target}
                              onChange={(e) => editDraft(index, { targets: question.targets.map((value, position) => position === targetIndex ? e.target.value : value) })}
                              aria-label={`Правий варіант ${String.fromCharCode(65 + targetIndex)}`}
                              placeholder={`Опис ${String.fromCharCode(65 + targetIndex)}...`}
                            />
                          </div>
                        ))}
                      </div>
                    </div>
                    <div className="draft-matching-pairs-panel">
                      <span className="draft-section-title">Поняття та правильні пари:</span>
                      <div className="draft-pairs-list">
                        {question.options.map((option, optionIndex) => (
                          <div className="draft-matching-pair-row" key={optionIndex}>
                            <span className="draft-pair-num">{optionIndex + 1}</span>
                            <input
                              className="draft-pair-term-input"
                              value={option}
                              onChange={(e) => editDraft(index, { options: question.options.map((value, position) => position === optionIndex ? e.target.value : value) })}
                              aria-label={`Ліва частина пари ${optionIndex + 1}`}
                              placeholder={`Поняття ${optionIndex + 1}...`}
                            />
                            <span className="draft-pair-arrow">→</span>
                            <select
                              className="draft-pair-target-select"
                              value={question.correct[optionIndex]}
                              onChange={(e) => editDraft(index, { correct: question.correct.map((value, position) => position === optionIndex ? Number(e.target.value) : value) })}
                              aria-label={`Правий варіант для пари ${optionIndex + 1}`}
                            >
                              {question.targets.map((target, targetIndex) => (
                                <option key={targetIndex} value={targetIndex}>
                                  {String.fromCharCode(65 + targetIndex)}: {target.length > 55 ? target.slice(0, 52) + "…" : target}
                                </option>
                              ))}
                            </select>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                ) : <div className="draft-options">
                  {question.options.map((option, optionIndex) => (
                    <label className="draft-option" key={optionIndex}>
                      <input
                        type={question.type === "multiple" ? "checkbox" : "radio"}
                        name={`correct-${index}`}
                        checked={question.type === "multiple" ? question.correct.includes(optionIndex) : question.correct === optionIndex}
                        onChange={() => editDraft(index, { correct: question.type === "multiple" ? (question.correct.includes(optionIndex) ? question.correct.filter((value) => value !== optionIndex) : [...question.correct, optionIndex].sort((a, b) => a - b)) : optionIndex })}
                        aria-label={`Правильний варіант ${optionIndex + 1} для питання ${index + 1}`}
                      />
                      <input
                        value={option}
                        onChange={(e) => editDraft(index, { options: question.options.map((value, position) => position === optionIndex ? e.target.value : value) })}
                        aria-label={`Варіант ${optionIndex + 1} для питання ${index + 1}`}
                      />
                    </label>
                  ))}
                </div>}
              </div>
            ))}
            {errors.draft && <small className="error-text">{errors.draft}</small>}
          </div>
        )}
        <div className="form-actions">
          <Button variant="ghost" type="button" onClick={() => go("tests")}>
            Скасувати
          </Button>
          <Button icon={Sparkles} disabled={busy || (!draft && data.generationReady === false)}>
            {busy
              ? (draft ? "Збереження…" : (creatorRole === "student" ? "Створення тесту…" : "Генерація…"))
              : (draft ? "Зберегти тест" : (creatorRole === "student" ? "Створити та пройти тест" : "Згенерувати питання"))}
          </Button>
        </div>
      </form>
      {loading && <div className="generation-overlay" role="status" aria-live="polite">
        <div className="generation-modal">
          <div className="generation-icon"><LoaderCircle size={38} /><Sparkles size={20} /></div>
          <span className="generation-eyebrow">{loading === "pdf" ? "ІМПОРТ МАТЕРІАЛУ" : "СТВОРЕННЯ ТЕСТУ"}</span>
          <h2>{loading === "pdf" ? "Читаємо ваш PDF" : "Генеруємо запитання"}</h2>
          <p>{loading === "pdf" ? "Витягуємо текст зі сторінок документа." : "Локальна модель аналізує матеріал і готує запитання. Це може зайняти трохи часу."}</p>
          <div className="generation-dots"><i /><i /><i /></div>
        </div>
      </div>}
    </>
  );
}
function answerComplete(question, answer) {
  if (question.type === "matching") return Array.isArray(answer) && answer.length === 4 && answer.every((value) => Number.isInteger(value)) && new Set(answer).size === 4;
  if (question.type === "multiple") return Array.isArray(answer) && answer.length > 0;
  return Number.isInteger(answer);
}
function Quiz({ test, onFinish, onClose, busy }) {
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState({});
  const q = test.questions[index];
  return (
    <div className="quiz">
      <div className="quiz-top">
        <button className="back" onClick={onClose}>
          <X size={19} /> Вийти з тесту
        </button>
        <strong>{test.title}</strong>
        <span>
          {index + 1} / {test.questions.length}
        </span>
      </div>
      <div className="quiz-content">
        <div className="progress">
          <span
            style={{ width: `${((index + 1) / test.questions.length) * 100}%` }}
          />
        </div>
        <div className="quiz-meta">
          <span>ПИТАННЯ {String(index + 1).padStart(2, "0")}</span>
          <span>{test.difficulty} рівень</span>
        </div>
        <h1>{q.text}</h1>
        {q.type === "multiple" ? (
          <div className="multiple-badge-card">
            <div className="multiple-badge-tag">
              <CheckSquare size={16} /> КІЛЬКА ВАРІАНТІВ ВІДПОВІДІ
            </div>
            <div className="multiple-badge-desc">
              <span>Виберіть <strong>2 або більше</strong> правильних тверджень (квадратні чекбокси).</span>
              <span className="multiple-badge-count">
                Обрано: <strong>{(answers[index] || []).length}</strong> з 4
              </span>
            </div>
          </div>
        ) : (
          <p>{q.type === "matching" ? "Для кожного поняття виберіть пару. Кожен опис використовується один раз." : "Виберіть одну правильну відповідь"}</p>
        )}
        {q.type === "matching" ? (
          <div className="matching-quiz-container">
            <div className="matching-ref-box">
              <span className="matching-ref-heading">Описи для зіставлення:</span>
              <div className="matching-ref-grid">
                {q.targets.map((target, targetIndex) => {
                  const letter = String.fromCharCode(65 + targetIndex);
                  const isUsed = Array.isArray(answers[index]) && answers[index].includes(targetIndex);
                  return (
                    <div key={targetIndex} className={`matching-ref-item ${isUsed ? "used" : ""}`}>
                      <span className="matching-ref-badge">{letter}</span>
                      <span className="matching-ref-text">{target}</span>
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="matching-pairs-area">
              <span className="matching-pairs-heading">Зіставте кожне поняття з відповідним описом:</span>
              <div className="matching-pairs-grid">
                {q.options.map((option, optIdx) => {
                  const selectedTarget = answers[index]?.[optIdx];
                  const hasSelection = selectedTarget != null && selectedTarget !== "";
                  return (
                    <div key={optIdx} className={`matching-card ${hasSelection ? "selected" : ""}`}>
                      <div className="matching-card-left">
                        <span className="matching-card-num">{optIdx + 1}</span>
                        <span className="matching-card-term">{option}</span>
                      </div>
                      <div className="matching-card-divider">→</div>
                      <div className="matching-card-right">
                        <select
                          value={selectedTarget ?? ""}
                          onChange={(e) => {
                            const val = e.target.value === "" ? null : Number(e.target.value);
                            const next = [...(answers[index] || Array(q.options.length).fill(null))];
                            next[optIdx] = val;
                            setAnswers({ ...answers, [index]: next });
                          }}
                          aria-label={`Відповідність для ${option}`}
                        >
                          <option value="">Оберіть опис (A, B, C, D)...</option>
                          {q.targets.map((target, targetIndex) => {
                            const letter = String.fromCharCode(65 + targetIndex);
                            const usedElsewhere = Array.isArray(answers[index]) && answers[index].some((v, p) => p !== optIdx && v === targetIndex);
                            return (
                              <option key={targetIndex} value={targetIndex} disabled={usedElsewhere}>
                                {letter}: {target.length > 55 ? target.slice(0, 52) + "…" : target} {usedElsewhere ? " (вже обрано)" : ""}
                              </option>
                            );
                          })}
                        </select>
                        {hasSelection && (
                          <div className="matching-selected-preview">
                            <span className="preview-letter">{String.fromCharCode(65 + selectedTarget)}</span>
                            <span className="preview-text">{q.targets[selectedTarget]}</span>
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="matching-status-note">
              {Array.isArray(answers[index]) && answers[index].filter((v) => v != null).length === 4 && new Set(answers[index]).size === 4 ? (
                <span className="status-success">✓ Усі 4 пари успішно зіставлено</span>
              ) : (
                <span className="status-pending">
                  Зіставлено {answers[index]?.filter((v) => v != null).length || 0} із 4 пар (кожен опис використовується рівно один раз)
                </span>
              )}
            </div>
          </div>
        ) : q.type === "multiple" ? (
          <div className="options options-multiple">
            {q.options.map((o, i) => {
              const selected = (answers[index] || []).includes(i);
              return (
                <button
                  key={i}
                  type="button"
                  className={`option-btn-multiple ${selected ? "selected" : ""}`}
                  onClick={() =>
                    setAnswers({
                      ...answers,
                      [index]: selected
                        ? answers[index].filter((value) => value !== i)
                        : [...(answers[index] || []), i].sort((a, b) => a - b),
                    })
                  }
                >
                  <span className={`custom-checkbox ${selected ? "checked" : ""}`}>
                    {selected && <Check size={14} strokeWidth={3} />}
                  </span>
                  <span className="multiple-letter-tag">{String.fromCharCode(65 + i)}</span>
                  <span className="multiple-option-text">{o}</span>
                  {selected && <span className="selected-pill">Обрано</span>}
                </button>
              );
            })}
          </div>
        ) : (
          <div className="options options-single">
            {q.options.map((o, i) => {
              const selected = answers[index] === i;
              return (
                <button
                  key={i}
                  type="button"
                  className={`option-btn-single ${selected ? "selected" : ""}`}
                  onClick={() => setAnswers({ ...answers, [index]: i })}
                >
                  <span className="single-letter-tag">{String.fromCharCode(65 + i)}</span>
                  <span className="single-option-text">{o}</span>
                  {selected && <CheckCircle2 size={19} />}
                </button>
              );
            })}
          </div>
        )}
        <div className="quiz-actions">
          <Button
            variant="ghost"
            icon={ChevronLeft}
            disabled={index === 0}
            onClick={() => setIndex(index - 1)}
          >
            Назад
          </Button>
          {index < test.questions.length - 1 ? (
            <Button
              disabled={!answerComplete(q, answers[index])}
              onClick={() => setIndex(index + 1)}
            >
              Далі <ChevronRight size={17} />
            </Button>
          ) : (
            <Button
              disabled={
                test.questions.some((question, position) => !answerComplete(question, answers[position])) || busy
              }
              onClick={() => onFinish(test.id, answers)}
            >
              {busy ? "Збереження…" : "Завершити тест"} <ArrowRight size={17} />
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}
function Result({ result, test, go, retry }) {
  return (
    <div className="result">
      <span className="result-spark">✦</span>
      <div className="result-circle">
        <strong>{result.score}%</strong>
        <span>результат</span>
      </div>
      <span className="eyebrow">ТЕСТ ЗАВЕРШЕНО</span>
      <h1>
        {result.score >= 80
          ? "Чудова робота!"
          : result.score >= 60
            ? "Хороший результат!"
            : "Продовжуйте навчатися!"}
      </h1>
      <p>
        Ви правильно відповіли на {result.correct} із {result.total} питань
        тесту «{test.title}».
      </p>
      <div>
        <Button variant="ghost" onClick={() => go("history")}>
          Переглянути історію
        </Button>
        <Button onClick={retry}>
          Пройти ще раз <ArrowRight size={17} />
        </Button>
      </div>
    </div>
  );
}
function History({ data, onOpen }) {
  return (
    <>
      <div className="page-head">
        <div>
          <span className="eyebrow">ВАШ ПРОГРЕС</span>
          <h1>Історія проходжень</h1>
          <p>Кожна завершена спроба зберігається окремо.</p>
        </div>
        <span className="summary">
          <TrendingUp size={17} /> Середній бал {data.average}%
        </span>
      </div>
      <div className="history-layout">
        <div className="history-card">
          <div className="history-head">
            <h2>Усі спроби</h2>
            <span>{data.attempts.length} записів</span>
          </div>
          {data.attempts.length ? (
            data.attempts.map((a) => {
              const t = data.tests.find((t) => t.id === a.testId);
              return (
                <button
                  type="button"
                  className="history-row"
                  key={a.id}
                  onClick={() => onOpen(a.id)}
                  aria-label={`Переглянути спробу: ${a.testTitle || t?.title || "Видалений тест"}, ${a.score}%`}
                >
                  <span className={`history-icon ${a.accent || t?.accent || "blue"}`}>
                    <BookOpen size={20} />
                  </span>
                  <div>
                    <strong>{a.testTitle || t?.title || "Видалений тест"}</strong>
                    <span>
                      {a.subject || t?.subject || "Тест"} · {longDate(a.completedAt)}
                    </span>
                  </div>
                  <b
                    className={`score ${a.score >= 80 ? "high" : a.score >= 60 ? "medium" : "low"}`}
                  >
                    {a.score}%
                  </b>
                  <ChevronRight size={18} />
                </button>
              );
            })
          ) : (
            <Empty
              title="Історія порожня"
              text="Пройдіть тест, і результат з’явиться тут."
            />
          )}
        </div>
        <aside className="insight">
          <span className="stat-icon violet">
            <BarChart3 size={24} />
          </span>
          <span className="eyebrow">КОРОТКО ПРО ПРОГРЕС</span>
          <h3>{data.average}%</h3>
          <p>
            Середній відсоток за всіма {data.attempts.length} завершеними
            спробами.
          </p>
          <div>
            <span>Найкраща спроба</span>
            <strong>
              {Math.max(0, ...data.attempts.map((a) => a.score))}%
            </strong>
          </div>
          <div>
            <span>Пройдено разів</span>
            <strong>{data.attempts.length}</strong>
          </div>
        </aside>
      </div>
    </>
  );
}
function reviewAnswer(question, answer) {
  if (answer == null) return "Не вибрано";
  if (question.type === "matching") return question.options.map((left, index) => `${left} → ${question.targets[answer[index]] ?? "—"}`).join("; ");
  if (question.type === "multiple") return answer.map((index) => question.options[index]).join(", ");
  return question.options[answer] ?? "Недоступна";
}
function reviewCorrect(question) {
  if (question.type === "matching") return Array.isArray(question.selected) && question.selected.every((value, index) => value === question.correct[index]);
  if (question.type === "multiple") return Array.isArray(question.selected) && question.selected.length === question.correct.length && question.selected.every((value) => question.correct.includes(value));
  return question.selected === question.correct;
}
function AttemptDetails({ data, attemptId, go }) {
  const attempt = data.attempts.find((item) => item.id === attemptId);
  if (!attempt) {
    return (
      <div className="attempt-details">
        <Button variant="ghost" onClick={() => go("history")} icon={ArrowLeft}>
          До історії
        </Button>
        <Empty title="Спробу не знайдено" text="Цей запис більше не доступний." />
      </div>
    );
  }
  const test = data.tests.find((item) => item.id === attempt.testId);
  const review = attempt.review;
  return (
    <div className="attempt-details">
      <button className="back" onClick={() => go("history")}>
        <ArrowLeft size={18} /> До історії
      </button>
      <div className="page-head">
        <div>
          <span className="eyebrow">ДЕТАЛІ СПРОБИ</span>
          <h1>{attempt.testTitle || test?.title || "Видалений тест"}</h1>
          <p>Завершено {longDate(attempt.completedAt)}</p>
        </div>
      </div>
      <section className="attempt-summary">
        <span className={`score ${attempt.score >= 80 ? "high" : attempt.score >= 60 ? "medium" : "low"}`}>
          {attempt.score}%
        </span>
        <div>
          <strong>Результат проходження</strong>
          <p>{attempt.correct != null && attempt.total != null
            ? `Правильних відповідей: ${attempt.correct} із ${attempt.total}.`
            : "Для цієї старої спроби збережено лише загальний відсоток."}</p>
        </div>
      </section>
      {Array.isArray(review) && review.length > 0 ? (
        <section className="attempt-review">
          <h2>Відповіді на питання</h2>
          {review.map((question, index) => (
            <article className="attempt-question" key={index}>
              <div className="attempt-q-head">
                <span>Питання {index + 1}</span>
                <span className={`attempt-type-badge ${question.type}`}>
                  {question.type === "multiple" ? "Кілька виборів" : question.type === "matching" ? "Зіставлення" : "Один вибір"}
                </span>
              </div>
              <h3>{question.text}</h3>
              {question.type === "matching" ? (
                <div className="matching-review-box">
                  <div className="matching-review-list">
                    {question.options.map((option, optIdx) => {
                      const userChoice = question.selected?.[optIdx];
                      const correctChoice = question.correct?.[optIdx];
                      const isCorrect = userChoice === correctChoice;
                      const userLetter = userChoice != null ? String.fromCharCode(65 + userChoice) : "-";
                      const correctLetter = correctChoice != null ? String.fromCharCode(65 + correctChoice) : "-";
                      return (
                        <div key={optIdx} className={`matching-review-pair ${isCorrect ? "correct" : "incorrect"}`}>
                          <div className="matching-review-term">
                            <span className="term-num">{optIdx + 1}</span>
                            <strong>{option}</strong>
                          </div>
                          <div className="matching-review-answers">
                            <div className="choice-row">
                              <span className="choice-label">Ваша відповідь:</span>
                              <span className={`choice-badge ${isCorrect ? "badge-correct" : "badge-incorrect"}`}>
                                {userLetter}) {userChoice != null ? question.targets[userChoice] : "Не вибрано"}
                              </span>
                            </div>
                            {!isCorrect && (
                              <div className="choice-row">
                                <span className="choice-label">Правильна відповідь:</span>
                                <span className="choice-badge badge-correct">
                                  {correctLetter}) {question.targets[correctChoice]}
                                </span>
                              </div>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              ) : question.type === "multiple" ? (
                <div className="multiple-review-box">
                  <div className="multiple-review-list">
                    {question.options.map((option, optIdx) => {
                      const userSelected = Array.isArray(question.selected) && question.selected.includes(optIdx);
                      const isCorrectAnswer = Array.isArray(question.correct) && question.correct.includes(optIdx);
                      return (
                        <div
                          key={optIdx}
                          className={`multiple-review-option ${
                            userSelected
                              ? isCorrectAnswer
                                ? "opt-correct"
                                : "opt-wrong"
                              : isCorrectAnswer
                                ? "opt-missed"
                                : "opt-neutral"
                          }`}
                        >
                          <span className={`review-checkbox ${userSelected ? "checked" : ""}`}>
                            {userSelected && <Check size={12} strokeWidth={3} />}
                          </span>
                          <span className="review-letter">{String.fromCharCode(65 + optIdx)}</span>
                          <span className="review-text">{option}</span>
                          <span className="review-tag">
                            {userSelected && isCorrectAnswer && "✓ Обрано вірно"}
                            {userSelected && !isCorrectAnswer && "✕ Помилково обрано"}
                            {!userSelected && isCorrectAnswer && "⚠ Пропущено правильну"}
                          </span>
                        </div>
                      );
                    })}
                  </div>
                </div>
              ) : (
                <>
                  <p>Ваша відповідь: <strong>{reviewAnswer(question, question.selected)}</strong></p>
                  <p>Правильна відповідь: <strong>{reviewAnswer(question, question.correct)}</strong></p>
                </>
              )}
              <span className={reviewCorrect(question) ? "attempt-correct" : "attempt-incorrect"}>
                {reviewCorrect(question) ? "Правильно" : "Помилка"}
              </span>
            </article>
          ))}
        </section>
      ) : (
        <p className="attempt-legacy-note">Відповіді для цієї спроби не зберігалися. Детальний перегляд буде доступний для нових проходжень.</p>
      )}
    </div>
  );
}
function Friends({ friends, requests, reload, notify, busy, setBusy, onOpen, onRemoveFriend }) {
  const [username, setUsername] = useState("");
  async function send(e) {
    e.preventDefault();
    try {
      setBusy(true);
      await api.friendRequest(username);
      setUsername("");
      await reload();
      notify("Запит на дружбу надіслано.");
    } catch (e) {
      notify(e.message, "error");
    } finally {
      setBusy(false);
    }
  }
  async function respond(id, action) {
    try {
      setBusy(true);
      await api.respondRequest(id, action);
      await reload();
      notify(action === "accept" ? "Запит прийнято." : "Запит відхилено.");
    } catch (e) {
      notify(e.message, "error");
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <div className="page-head">
        <div>
          <span className="eyebrow">НАВЧАЙТЕСЯ РАЗОМ</span>
          <h1>Друзі</h1>
          <p>Діліться тестами та підтримуйте одне одного.</p>
        </div>
        <span className="summary">
          <UsersRound size={17} /> {friends.length} друзів
        </span>
      </div>
      <div className="friends-layout">
        <div>
          <div className="friends-card">
            <h2>Мої друзі</h2>
            {friends.length ? (
              friends.map((f) => (
                <div className="friend-row-item" key={f.id}>
                  <button
                    type="button"
                    className="person person-button"
                    onClick={() => onOpen(f.id)}
                    aria-label={`Відкрити профіль ${f.name}`}
                  >
                    <Avatar initials={f.initials} tone={f.tone} />
                    <div>
                      <strong>{f.name}</strong>
                      <span>@{f.username}</span>
                    </div>
                    <span className="friend-status">
                      <i /> Друг
                    </span>
                    <ChevronRight size={18} />
                  </button>
                  <button
                    type="button"
                    className="friend-remove-btn"
                    title={`Видалити ${f.name} з друзів`}
                    aria-label={`Видалити ${f.name} з друзів`}
                    disabled={busy}
                    onClick={(e) => {
                      e.stopPropagation();
                      onRemoveFriend(f);
                    }}
                  >
                    <UserMinus size={18} />
                  </button>
                </div>
              ))
            ) : (
              <p className="no-requests">У вас поки немає друзів. Надішліть запит праворуч!</p>
            )}
          </div>
          <div className="friends-card">
            <h2>Запити в друзі</h2>
            {requests.length ? (
              requests.map((r) => (
                <div className="person" key={r.id}>
                  <Avatar initials={r.initials} tone={r.tone} />
                  <div>
                    <strong>{r.name}</strong>
                    <span>
                      @{r.username} ·{" "}
                      {r.direction === "incoming"
                        ? "хоче додати вас"
                        : "очікує підтвердження"}
                    </span>
                  </div>
                  {r.direction === "incoming" ? (
                    <div className="request-actions">
                      <button
                        onClick={() => respond(r.id, "reject")}
                        disabled={busy}
                        title="Відхилити"
                      >
                        <X size={18} />
                      </button>
                      <button
                        className="accept"
                        onClick={() => respond(r.id, "accept")}
                        disabled={busy}
                        title="Прийняти"
                      >
                        <Check size={18} />
                      </button>
                    </div>
                  ) : (
                    <span className="pending">Очікує</span>
                  )}
                </div>
              ))
            ) : (
              <p className="no-requests">Нових запитів немає.</p>
            )}
          </div>
        </div>
        <aside className="add-friend">
          <span className="add-icon">
            <UserRoundPlus size={24} />
          </span>
          <h2>Додати друга</h2>
          <p>Введіть ім’я користувача, щоб надіслати запит.</p>
          <form onSubmit={send}>
            <label className="field">
              <span>Ім’я користувача</span>
              <input
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="Наприклад, maria.k"
              />
            </label>
            <Button icon={Plus} disabled={busy}>
              Надіслати запит
            </Button>
          </form>
          <small>Тести друзів доступні після підтвердження запиту.</small>
        </aside>
      </div>
    </>
  );
}
function Modal({ test, mode, onClose, onSave, onDelete, busy }) {
  const [form, setForm] = useState({
    title: test.title,
    subject: test.subject,
    description: test.description,
  });
  const [tab, setTab] = useState("general");
  const [questions, setQuestions] = useState(null);
  const [loadingQuestions, setLoadingQuestions] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (mode === "edit" && test?.id) {
      setLoadingQuestions(true);
      api
        .getTestEdit(test.id)
        .then((res) => {
          if (res?.questions) {
            setQuestions(res.questions);
          }
        })
        .catch((err) => {
          console.error("Помилка завантаження питань:", err);
        })
        .finally(() => setLoadingQuestions(false));
    }
  }, [mode, test?.id]);

  const editQuestion = (index, patch) => {
    setQuestions((prev) =>
      prev.map((q, i) => (i === index ? { ...q, ...patch } : q))
    );
    setError("");
  };

  const handleSave = () => {
    if (!form.title.trim()) {
      setError("Укажіть назву тесту.");
      return;
    }
    if (questions) {
      for (let i = 0; i < questions.length; i++) {
        const q = questions[i];
        if (!q.text.trim()) {
          setError(`Заповніть формулювання для питання ${i + 1}.`);
          return;
        }
        if (q.options.some((opt) => !opt.trim())) {
          setError(`Заповніть усі варіанти відповідей для питання ${i + 1}.`);
          return;
        }
        if (q.type === "multiple" && (!Array.isArray(q.correct) || q.correct.length < 2 || q.correct.length > 3)) {
          setError(`Для питання ${i + 1} (кілька виборів) позначте 2 або 3 правильні варіанти.`);
          return;
        }
        if (q.type === "matching") {
          if (!Array.isArray(q.targets) || q.targets.some((t) => !t.trim()) || new Set(q.correct).size !== 4) {
            setError(`Для питання ${i + 1} (зіставлення) заповніть 4 унікальні пари без повторів.`);
            return;
          }
        }
      }
    }
    onSave(test.id, {
      ...form,
      ...(questions ? { questions } : {}),
    });
  };

  return (
    <div className="backdrop" role="presentation" onMouseDown={onClose}>
      <div
        className={`modal ${mode === "edit" ? "modal-wide" : ""}`}
        role="dialog"
        aria-modal="true"
        onMouseDown={(e) => e.stopPropagation()}
      >
        <div className="modal-head">
          <h2>{mode === "edit" ? "Редагувати тест" : "Видалити тест?"}</h2>
          <button onClick={onClose} aria-label="Закрити">
            <X size={21} />
          </button>
        </div>

        {mode === "edit" ? (
          <>
            <div className="modal-tabs">
              <button
                type="button"
                className={`modal-tab-btn ${tab === "general" ? "active" : ""}`}
                onClick={() => setTab("general")}
              >
                Основні дані
              </button>
              <button
                type="button"
                className={`modal-tab-btn ${tab === "questions" ? "active" : ""}`}
                onClick={() => setTab("questions")}
              >
                Питання тесту {questions ? `(${questions.length})` : ""}
              </button>
            </div>

            <div className="modal-body">
              {tab === "general" ? (
                <>
                  <label className="field">
                    <span>Назва тесту <em>*</em></span>
                    <input
                      value={form.title}
                      onChange={(e) => {
                        setForm({ ...form, title: e.target.value });
                        setError("");
                      }}
                      placeholder="Назва тесту"
                      maxLength="120"
                    />
                  </label>
                  <label className="field">
                    <span>Предмет</span>
                    <input
                      value={form.subject}
                      onChange={(e) =>
                        setForm({ ...form, subject: e.target.value })
                      }
                      placeholder="Предмет"
                    />
                  </label>
                  <label className="field">
                    <span>Опис</span>
                    <textarea
                      rows="4"
                      value={form.description}
                      onChange={(e) =>
                        setForm({ ...form, description: e.target.value })
                      }
                      placeholder="Короткий опис або примітки до тесту..."
                    />
                  </label>
                </>
              ) : (
                <div className="modal-questions-list">
                  {loadingQuestions ? (
                    <div className="modal-loading-questions">
                      <LoaderCircle size={24} className="spin" />
                      <span>Завантаження питань тесту...</span>
                    </div>
                  ) : !questions ? (
                    <p className="modal-hint">Не вдалося завантажити питання.</p>
                  ) : (
                    questions.map((question, index) => (
                      <div className="draft-question" key={index}>
                        <label className="field">
                          <span>
                            Питання {index + 1} ·{" "}
                            {question.type === "multiple"
                              ? "Кілька відповідей"
                              : question.type === "matching"
                                ? "Зіставлення"
                                : "Одна відповідь"}
                          </span>
                          <input
                            value={question.text}
                            onChange={(e) =>
                              editQuestion(index, { text: e.target.value })
                            }
                          />
                        </label>

                        {question.type === "matching" ? (
                          <div className="draft-matching-editor">
                            <div className="draft-matching-targets-panel">
                              <span className="draft-section-title">Описи (праві варіанти):</span>
                              <div className="draft-targets-list">
                                {question.targets.map((target, targetIndex) => (
                                  <div className="draft-target-row" key={targetIndex}>
                                    <span className="draft-target-letter">
                                      {String.fromCharCode(65 + targetIndex)}
                                    </span>
                                    <input
                                      value={target}
                                      onChange={(e) =>
                                        editQuestion(index, {
                                          targets: question.targets.map((val, pos) =>
                                            pos === targetIndex ? e.target.value : val
                                          ),
                                        })
                                      }
                                      placeholder={`Опис ${String.fromCharCode(65 + targetIndex)}...`}
                                    />
                                  </div>
                                ))}
                              </div>
                            </div>
                            <div className="draft-matching-pairs-panel">
                              <span className="draft-section-title">Поняття та правильні пари:</span>
                              <div className="draft-pairs-list">
                                {question.options.map((option, optionIndex) => (
                                  <div className="draft-matching-pair-row" key={optionIndex}>
                                    <span className="draft-pair-num">{optionIndex + 1}</span>
                                    <input
                                      className="draft-pair-term-input"
                                      value={option}
                                      onChange={(e) =>
                                        editQuestion(index, {
                                          options: question.options.map((val, pos) =>
                                            pos === optionIndex ? e.target.value : val
                                          ),
                                        })
                                      }
                                      placeholder={`Поняття ${optionIndex + 1}...`}
                                    />
                                    <span className="draft-pair-arrow">→</span>
                                    <select
                                      className="draft-pair-target-select"
                                      value={question.correct[optionIndex]}
                                      onChange={(e) =>
                                        editQuestion(index, {
                                          correct: question.correct.map((val, pos) =>
                                            pos === optionIndex ? Number(e.target.value) : val
                                          ),
                                        })
                                      }
                                    >
                                      {question.targets.map((target, targetIndex) => (
                                        <option key={targetIndex} value={targetIndex}>
                                          {String.fromCharCode(65 + targetIndex)}:{" "}
                                          {target.length > 55 ? target.slice(0, 52) + "…" : target}
                                        </option>
                                      ))}
                                    </select>
                                  </div>
                                ))}
                              </div>
                            </div>
                          </div>
                        ) : (
                          <div className="draft-options">
                            {question.options.map((option, optionIndex) => (
                              <label className="draft-option" key={optionIndex}>
                                <input
                                  type={question.type === "multiple" ? "checkbox" : "radio"}
                                  name={`modal-correct-${index}`}
                                  checked={
                                    question.type === "multiple"
                                      ? question.correct.includes(optionIndex)
                                      : question.correct === optionIndex
                                  }
                                  onChange={() =>
                                    editQuestion(index, {
                                      correct:
                                        question.type === "multiple"
                                          ? question.correct.includes(optionIndex)
                                            ? question.correct.filter((val) => val !== optionIndex)
                                            : [...question.correct, optionIndex].sort((a, b) => a - b)
                                          : optionIndex,
                                    })
                                  }
                                />
                                <input
                                  value={option}
                                  onChange={(e) =>
                                    editQuestion(index, {
                                      options: question.options.map((val, pos) =>
                                        pos === optionIndex ? e.target.value : val
                                      ),
                                    })
                                  }
                                  placeholder={`Варіант ${optionIndex + 1}`}
                                />
                              </label>
                            ))}
                          </div>
                        )}
                      </div>
                    ))
                  )}
                </div>
              )}
              {error && <small className="error-text" style={{ display: "block", marginTop: "10px" }}>{error}</small>}
            </div>
          </>
        ) : (
          <p>
            «{test.title}» буде прибрано з бібліотеки. Історія ваших спроб
            залишиться.
          </p>
        )}

        <div className="modal-actions">
          <Button variant="ghost" onClick={onClose}>
            Скасувати
          </Button>
          <Button
            variant={mode === "delete" ? "danger" : "primary"}
            disabled={busy || (mode === "edit" && !form.title.trim())}
            onClick={() =>
              mode === "edit" ? handleSave() : onDelete(test.id)
            }
          >
            {mode === "edit" ? "Зберегти" : "Видалити"}
          </Button>
        </div>
      </div>
    </div>
  );
}

export default function App() {
  const [page, setPage] = useState(new URLSearchParams(window.location.search).get("view") === "profile" ? "profile" : "dashboard"),
    [data, setData] = useState(null),
    [people, setPeople] = useState({ friends: [], requests: [] }),
    [friendProfile, setFriendProfile] = useState(null),
    [tab, setTab] = useState("own"),
    [search, setSearch] = useState(""),
    [quiz, setQuiz] = useState(null),
    [result, setResult] = useState(null),
    [selectedAttemptId, setSelectedAttemptId] = useState(null),
    [modal, setModal] = useState(null),
    [friendToDelete, setFriendToDelete] = useState(null),
    [busy, setBusy] = useState(false),
    [toast, setToast] = useState(null),
    [menu, setMenu] = useState(false);
  async function reload() {
    const [a, b] = await Promise.all([api.overview(), api.friends()]);
    setData(a);
    setPeople(b);
  }
  useEffect(() => {
    reload().catch((e) => notify(e.message, "error"));
  }, []);
  function notify(message, type = "success") {
    setToast({ message, type });
    setTimeout(() => setToast(null), 4000);
  }
  function go(p) {
    setPage(p);
    setMenu(false);
    window.history.replaceState(null, "", p === "profile" ? "/?view=profile" : "/");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  async function openFriend(id) {
    setFriendProfile(null);
    go("friendProfile");
    try {
      setFriendProfile(await api.friendProfile(id));
    } catch (e) {
      notify(e.message, "error");
      go("friends");
    }
  }
  async function run(task, success) {
    try {
      setBusy(true);
      await task();
      await reload();
      if (success) notify(success);
    } catch (e) {
      notify(e.message, "error");
    } finally {
      setBusy(false);
    }
  }
  function start(t) {
    setQuiz(t);
    setResult(null);
    go("quiz");
  }
  async function finish(id, answers) {
    try {
      setBusy(true);
      const r = await api.attempt({ testId: id, answers });
      await reload();
      setResult(r);
      go("result");
    } catch (e) {
      notify(e.message, "error");
    } finally {
      setBusy(false);
    }
  }
  async function create(form) {
    try {
      setBusy(true);
      await api.createTest(form);
      await reload();
      setTab("own");
      go("tests");
      notify(import.meta.env.VITE_USE_MOCKS === "1" ? "Тест створено в демо-режимі." : "Тест збережено в базі даних.");
    } catch (e) {
      notify(e.message, "error");
    } finally {
      setBusy(false);
    }
  }
  async function preview(form) {
    try {
      setBusy(true);
      return await api.previewTest(form);
    } catch (e) {
      notify(e.message, "error");
      return null;
    } finally {
      setBusy(false);
    }
  }
  async function save(id, form) {
    await run(() => api.updateTest(id, form), "Зміни збережено.");
    setModal(null);
  }
  async function remove(id) {
    await run(() => api.deleteTest(id), "Тест видалено.");
    setModal(null);
  }
  async function restore() {
    resetData();
    await reload();
    setFriendProfile(null);
    go("dashboard");
    notify("Демонстраційні дані відновлено.");
  }
  const cardProps = {
    onStart: start,
    onFavorite: (id) => { void run(() => api.favorites(id)); },
    onEdit: (test) => setModal({ test, mode: "edit" }),
    onDelete: (test) => setModal({ test, mode: "delete" }),
  };
  if (!data)
    return (
      <div className="loading">
        <span className="brand-mark">
          <Sparkles size={24} />
        </span>{" "}
        Завантаження Forma…
      </div>
    );
  const simple = ["quiz", "result"].includes(page);
  return (
    <div className={`app studio-theme ${simple ? "simple-app" : ""}`}>
      {!simple && (
        <>
          <div
            className={`overlay ${menu ? "show" : ""}`}
            role="presentation"
            onClick={() => setMenu(false)}
          />
          <aside className={`sidebar ${menu ? "open" : ""}`}>
            <button className="brand" onClick={() => go("dashboard")}>
              <span className="brand-mark">
                <Sparkles size={22} />
              </span>
              <span>
                forma<b>.</b>
              </span>
            </button>
            <div className="nav-group">
              <span className="side-label">ОСНОВНЕ</span>
              <nav>
                {nav.map(([id, label, Icon]) => (
                  <button
                    key={id}
                    className={`nav-item ${page === id || (page === "friendProfile" && id === "friends") ? "active" : ""}`}
                    onClick={() => go(id)}
                  >
                    <Icon size={20} />
                    <span>{label}</span>
                    {id === "friends" &&
                      people.requests.some(
                        (r) => r.direction === "incoming",
                      ) && <i />}
                  </button>
                ))}
              </nav>
            </div>
            <div className="side-bottom">
              <span className="side-label">ІНСТРУМЕНТИ</span>
              <button className={`nav-item ${page === "profile" ? "active" : ""}`} onClick={() => go("profile")}>
                <ShieldCheck size={20} /> Мій профіль
              </button>
              {window.__FORMA_ACCOUNT__?.role === "admin" && (
                <a className="nav-item account-link" href="/admin">
                  <UsersRound size={20} /> Адміністрування
                </a>
              )}
              {import.meta.env.VITE_USE_MOCKS === "1" && (
                <button className="nav-item" onClick={restore}>
                  <Settings2 size={20} /> Скинути демо
                </button>
              )}
              <div className="side-promo">
                <span>
                  <Sparkles size={20} />
                </span>
                <strong>Навчайтесь у своєму темпі</strong>
                <p>Створюйте тести й відстежуйте прогрес щодня.</p>
                <button onClick={() => go("create")}>
                  Новий тест <ArrowRight size={16} />
                </button>
              </div>
              <button className="side-user account-user-button" onClick={() => go("profile")} aria-label="Відкрити мій профіль">
                <Avatar initials={data.user.initials} />
                <div>
                  <strong>{data.user.name}</strong>
                  <span>{window.__FORMA_ACCOUNT__?.role === "admin" ? "Адміністратор" : "Особистий простір"}</span>
                </div>
              </button>
            </div>
          </aside>
        </>
      )}
      <div className="main-area">
        {!simple && (
          <header className="topbar">
            <div>
              <button
                className="menu-button"
                onClick={() => setMenu(true)}
                aria-label="Відкрити меню"
              >
                <Menu size={22} />
              </button>
              <span className="breadcrumb">
                Простір <ChevronRight size={15} />{" "}
                <strong>
                  {
                    {
                      dashboard: "Головна",
                      tests: "Тести",
                      create: "Новий тест",
                      friends: "Друзі",
                      friendProfile:
                        friendProfile?.friend.name || "Профіль друга",
                      history: "Історія",
                      profile: "Мій профіль",
                      attemptDetails: "Деталі спроби",
                    }[page]
                  }
                </strong>
              </span>
            </div>
            <div className="top-actions">
              <span className="demo">
                <i /> {import.meta.env.VITE_USE_MOCKS === "1" ? "Демо-режим" : "Підключено до сервера"}
              </span>
              <button
                className="bell"
                onClick={() => go("friends")}
                title="Запити в друзі"
              >
                <Bell size={20} />
                {people.requests.some((r) => r.direction === "incoming") && (
                  <i />
                )}
              </button>
              <button className="account-avatar-button" onClick={() => go("profile")} aria-label="Мій профіль"><Avatar initials={data.user.initials} small /></button>
            </div>
          </header>
        )}
        <main className={simple ? "simple-main" : page === "create" ? "content content-create" : "content"}>
          {page === "dashboard" && (
            <Dashboard data={data} go={go} cardProps={cardProps} />
          )}
          {page === "profile" && <AccountProfile data={data} go={go} />}
          {page === "tests" && (
            <Tests
              data={data}
              tab={tab}
              setTab={setTab}
              search={search}
              setSearch={setSearch}
              go={go}
              cardProps={cardProps}
            />
          )}
          {page === "create" && (
            <Create data={data} onCreate={create} onPreview={preview} go={go} busy={busy} />
          )}
          {page === "quiz" && quiz && (
            <Quiz
              key={quiz.id}
              test={quiz}
              onFinish={finish}
              onClose={() => go("tests")}
              busy={busy}
            />
          )}
          {page === "result" && quiz && result && (
            <Result
              result={result}
              test={quiz}
              go={go}
              retry={() => start(quiz)}
            />
          )}
          {page === "history" && <History data={data} onOpen={(id) => { setSelectedAttemptId(id); go("attemptDetails"); }} />}
          {page === "attemptDetails" && <AttemptDetails data={data} attemptId={selectedAttemptId} go={go} />}
          {page === "friends" && (
            <Friends
              friends={people.friends}
              requests={people.requests}
              reload={reload}
              notify={notify}
              busy={busy}
              setBusy={setBusy}
              onOpen={openFriend}
              onRemoveFriend={setFriendToDelete}
            />
          )}
          {page === "friendProfile" &&
            (friendProfile ? (
              <FriendProfile
                profile={friendProfile}
                onBack={() => go("friends")}
                onRemoveFriend={setFriendToDelete}
              >
                {friendProfile.tests.map((test) => (
                  <TestCard
                    key={test.id}
                    test={
                      data.tests.find((item) => item.id === test.id) || test
                    }
                    own={false}
                    {...cardProps}
                  />
                ))}
              </FriendProfile>
            ) : (
              <div className="loading friend-loading">
                Завантаження профілю…
              </div>
            ))}
        </main>
      </div>
      {modal && (
        <Modal
          key={modal.test.id}
          test={modal.test}
          mode={modal.mode}
          onClose={() => setModal(null)}
          onSave={save}
          onDelete={remove}
          busy={busy}
        />
      )}
      {friendToDelete && (
        <div className="backdrop" role="presentation" onMouseDown={() => setFriendToDelete(null)}>
          <div
            className="modal"
            role="dialog"
            aria-modal="true"
            onMouseDown={(e) => e.stopPropagation()}
          >
            <div className="modal-head">
              <h2>Видалити з друзів?</h2>
              <button onClick={() => setFriendToDelete(null)} aria-label="Закрити">
                <X size={21} />
              </button>
            </div>
            <p>
              Видалити <strong>{friendToDelete.name}</strong> (@{friendToDelete.username}) зі списку друзів? Тести та результати цього користувача більше не відображатимуться у вас.
            </p>
            <div className="modal-actions">
              <Button variant="ghost" onClick={() => setFriendToDelete(null)}>
                Скасувати
              </Button>
              <Button
                variant="danger"
                disabled={busy}
                onClick={async () => {
                  try {
                    setBusy(true);
                    await api.removeFriend(friendToDelete.id);
                    const name = friendToDelete.name;
                    setFriendToDelete(null);
                    if (friendProfile?.friend?.id === friendToDelete.id) {
                      setFriendProfile(null);
                      go("friends");
                    }
                    await reload();
                    notify(`«${name}» видалено з друзів.`);
                  } catch (err) {
                    notify(err.message, "error");
                  } finally {
                    setBusy(false);
                  }
                }}
              >
                Видалити
              </Button>
            </div>
          </div>
        </div>
      )}
      {toast && (
        <div className={`toast ${toast.type}`}>
          <span>
            {toast.type === "error" ? <X size={18} /> : <Check size={18} />}
          </span>
          {toast.message}
        </div>
      )}
    </div>
  );
}
