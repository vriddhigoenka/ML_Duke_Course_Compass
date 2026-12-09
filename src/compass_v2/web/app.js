/* AI-generated working v2 client. User/source text always uses textContent. */
const $ = (id) => document.getElementById(id),
  KEY = "duke-course-compass-goal-first-v2",
  OLD = "duke-course-compass-v1";
const make = (tag, text, cls) => {
  const n = document.createElement(tag);
  if (text !== undefined) n.textContent = text;
  if (cls) n.className = cls;
  return n;
};
const fresh = () => ({
  schema_version: 2,
  profile: {
    goal_type: "strengthen-foundations",
    career_category_id: null,
    role_id: null,
    industry_id: null,
    goal_text: "",
    completed_courses: [],
    academic_plans: [],
    preferences: { term: null, allow_graduate_courses: false },
    method: "hybrid",
    limit: 12,
  },
  shortlist: [],
  notes: {},
});
let state = fresh(),
  taxonomy,
  catalog = [],
  byid = {},
  bycode = {},
  last = null,
  modelInfo,
  skills = [],
  busy = false;
const groupLabels = {
  core: [
    "Core skills",
    "Highest-ranked matches under the current baseline. This is not an official degree-core designation.",
  ],
  supporting: [
    "Useful supporting courses",
    "Foundations and complementary topics worth considering.",
  ],
  unlock: [
    "Courses to unlock next",
    "Relevant targets with verified missing mandatory prerequisites.",
  ],
};
function notice(text) {
  $("notice").textContent = text;
}
function persist() {
  try {
    localStorage.setItem(KEY, JSON.stringify(state));
  } catch {
    notice("Browser storage unavailable; export your profile before closing.");
  }
}
async function api(path, data) {
  const r = await fetch(
    "/api/v2/" + path,
    data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }
      : {},
  );
  let out = await r.json();
  if (!r.ok)
    throw Error(
      typeof out.detail === "string"
        ? out.detail
        : JSON.stringify(out.detail || out),
    );
  return out;
}
function download(name, content, type) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const a = make("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 500);
}
function options(select, rows, empty) {
  select.replaceChildren();
  if (empty) {
    const o = make("option", empty);
    o.value = "";
    select.append(o);
  }
  for (const row of rows) {
    const o = make("option", row.label);
    o.value = row.id;
    select.append(o);
  }
}
function read() {
  const before = JSON.stringify(state.profile);
  const p = state.profile;
  p.career_category_id = $("category").value || null;
  p.role_id = $("role").value || null;
  p.industry_id = $("industry").value || null;
  p.goal_text = $("goal").value;
  p.preferences.term = $("term").value || null;
  p.preferences.allow_graduate_courses = $("graduate").checked;
  p.method = $("method").value;
  persist();
  summary();
  if (last && before !== JSON.stringify(p))
    notice(
      "Profile changed. Find courses again to update recommendations and checks.",
    );
}
function summary() {
  const p = state.profile,
    c = taxonomy.career_categories.find((c) => c.id === p.career_category_id),
    r = c?.roles.find((r) => r.id === p.role_id),
    i = taxonomy.industries.find((i) => i.id === p.industry_id);
  $("selectionSummary").textContent = [
    taxonomy.goal_types.find((g) => g.id === p.goal_type)?.label,
    r?.label || c?.label,
    i?.label,
  ]
    .filter(Boolean)
    .join(" · ");
  $("categoryOptional").textContent =
    p.goal_type === "explore-a-career" ? "choose a category" : "optional";
  const topics = r?.emphasis?.length ? r.emphasis : c?.topic_hints;
  const starter =
    p.goal_type === "build-a-project"
      ? "I want to build a project using"
      : p.goal_type === "prepare-for-research"
        ? "I want to prepare for research in"
        : "I want to strengthen my understanding of";
  $("suggestionText").textContent = topics?.length
    ? starter + " " + topics.slice(0, 4).join(", ") + "."
    : p.goal_type === "explore-a-career"
      ? "Choose a career category to see a suggested learning goal."
      : starter + " probability, programming, or another topic I choose.";
}
function hydrate() {
  const p = state.profile;
  $("category").value = p.career_category_id || "";
  roles();
  $("role").value = p.role_id || "";
  $("industry").value = p.industry_id || "";
  $("goal").value = p.goal_text;
  $("term").value = p.preferences.term || "";
  $("graduate").checked = p.preferences.allow_graduate_courses;
  $("method").value = p.method;
  renderTypes();
  renderCompleted();
  renderPlans();
  summary();
  $("count").textContent = state.shortlist.length;
}
function renderTypes() {
  const box = $("goalTypes");
  box.replaceChildren();
  for (const g of taxonomy.goal_types) {
    const b = make("button", g.label);
    b.setAttribute("aria-pressed", state.profile.goal_type === g.id);
    b.onclick = () => {
      state.profile.goal_type = g.id;
      renderTypes();
      summary();
      persist();
    };
    box.append(b);
  }
}
function roles() {
  const c = taxonomy.career_categories.find(
    (c) => c.id === $("category").value,
  );
  options($("role"), c?.roles || [], "Any role / no specialization");
}
function renderCompleted() {
  const box = $("completed");
  box.replaceChildren();
  for (const c of state.profile.completed_courses) {
    const b = make("button", c.code + " ×");
    b.setAttribute("aria-label", "Remove completed " + c.code);
    b.onclick = () => {
      state.profile.completed_courses = state.profile.completed_courses.filter(
        (x) => x.code !== c.code,
      );
      persist();
      renderCompleted();
      notice("Completed courses changed. Find courses again to update checks.");
    };
    box.append(b);
  }
}
function search() {
  const q = $("courseSearch").value.trim().toUpperCase();
  const box = $("courseOptions");
  box.replaceChildren();
  if (!q) return;
  const done = new Set(state.profile.completed_courses.map((c) => c.code));
  const matches = catalog
    .filter(
      (c) =>
        !done.has(c.code) && (c.code + " " + c.title).toUpperCase().includes(q),
    )
    .slice(0, 8);
  for (const c of matches) {
    const b = make("button", c.code + " · " + c.title);
    b.onclick = () => addCompletion(c.code);
    box.append(b);
  }
  if (
    /^[A-Z]+ [0-9][A-Z0-9-]*$/.test(q) &&
    !done.has(q) &&
    !matches.some((c) => c.code === q)
  ) {
    const b = make(
      "button",
      "Add exact completed code " + q + " (no catalog alias inferred)",
    );
    b.onclick = () => addCompletion(q);
    box.append(b);
  }
}
function addCompletion(code) {
  state.profile.completed_courses.push({
    code,
    status: "completed",
    grade: null,
    term: null,
    topic: null,
  });
  $("courseSearch").value = "";
  $("courseOptions").replaceChildren();
  renderCompleted();
  persist();
  if (last)
    notice("Completed courses changed. Find courses again to update checks.");
}
function renderPlans() {
  const box = $("plans");
  box.replaceChildren();
  state.profile.academic_plans.forEach((plan, index) => {
    const card = make("div", undefined, "academicPlan");
    const grid = make("div", undefined, "profileGrid");
    const fields = [
      ["program", "Program", ["CS", "ECE", "MATH", "STA"]],
      [
        "degree",
        "Degree",
        plan.program === "CS"
          ? ["BS"]
          : plan.program === "ECE"
            ? ["BSE"]
            : plan.program === "MATH"
              ? ["BS", "AB"]
              : ["BS", "BA"],
      ],
      ["entry_year", "Entry year", null],
      ["entry_term", "Entry term", ["Fall", "Spring", "Summer"]],
      [
        "requirement_plan_id",
        "Requirement plan",
        plan.program === "STA"
          ? ["", "stats-new", "stats-old"]
          : plan.program === "CS"
            ? ["", "cs-bs-2026"]
            : plan.program === "MATH"
              ? ["", "math-current"]
              : ["", "ece-legacy"],
      ],
      [
        "concentration",
        "Concentration",
        plan.program === "STA" && plan.degree === "BS"
          ? ["", "mathematical-statistics", "data-science"]
          : [""],
      ],
    ];
    for (const [key, label, choices] of fields) {
      const wrap = make("div");
      const lab = make("label", label);
      const id = "plan-" + index + "-" + key;
      lab.htmlFor = id;
      let input;
      if (choices) {
        input = make("select");
        options(
          input,
          choices.map((v) => ({ id: v, label: v || "Unknown / not selected" })),
        );
        input.value = plan[key] || "";
      } else {
        input = make("input");
        input.type = "number";
        input.min = "1950";
        input.max = "2100";
        input.value = plan[key] || "";
      }
      input.id = id;
      input.onchange = () => {
        plan[key] =
          key === "entry_year"
            ? input.value
              ? Number(input.value)
              : null
            : input.value || null;
        if (key === "program") {
          plan.degree = plan.program === "ECE" ? "BSE" : "BS";
          plan.concentration = null;
          plan.requirement_plan_id = null;
          renderPlans();
        }
        if (key === "degree" && plan.degree !== "BS") {
          plan.concentration = null;
          renderPlans();
        }
        persist();
      };
      wrap.append(lab, input);
      grid.append(wrap);
    }
    const remove = make("button", "Remove plan", "secondary");
    remove.onclick = () => {
      state.profile.academic_plans.splice(index, 1);
      renderPlans();
      persist();
    };
    card.append(grid, remove);
    box.append(card);
  });
}
function view(name) {
  for (const id of ["explore", "shortlist", "pathway", "map", "how"])
    $(id + "View").hidden = id !== name;
  for (const b of document.querySelectorAll("nav button"))
    b.classList.toggle("active", b.dataset.view === name);
  if (name === "shortlist") renderShortlist();
  if (name === "map") renderMap();
  if (name === "how") loadHow();
}
function source(ref) {
  const box = make("div");
  box.append(
    make(
      "p",
      ref.filename +
        (ref.page ? " · page " + ref.page : " · CSV row " + ref.row),
      "sourceMeta",
    ),
    make("small", "Source " + ref.id),
    make("blockquote", ref.excerpt),
  );
  return box;
}
function evidence(item) {
  const d = make("details", undefined, "courseEvidence");
  d.append(
    make("summary", "Description, preparation & source evidence"),
    make("p", item.description),
  );
  if (item.evidence_quote) d.append(make("blockquote", item.evidence_quote));
  d.append(make("p", item.readiness.detail));
  for (const s of item.evidence_refs) d.append(source(s));
  for (const match of item.requirement_matches) {
    d.append(
      make("p", match.title + " · " + match.status),
      make("p", match.condition),
    );
    for (const s of match.evidence_refs) d.append(source(s));
  }
  return d;
}
function save(id) {
  state.shortlist = state.shortlist.includes(id)
    ? state.shortlist.filter((x) => x !== id)
    : [...state.shortlist, id];
  persist();
  $("count").textContent = state.shortlist.length;
  if (last) renderGroups(last);
  renderShortlist();
}
function action(item) {
  const div = make("div");
  const b = make(
    "button",
    state.shortlist.includes(item.course_id) ? "✓ Saved" : "+ Save",
    "saveButton",
  );
  b.setAttribute(
    "aria-label",
    (state.shortlist.includes(item.course_id) ? "Remove " : "Save ") +
      item.code,
  );
  b.onclick = () => save(item.course_id);
  const path = make("button", "Pathway", "saveButton");
  path.onclick = () => {
    $("target").value = item.code;
    view("pathway");
    buildPathway();
  };
  div.append(b, path);
  return div;
}
function table(items) {
  const wrap = make("div", undefined, "tableWrap");
  wrap.tabIndex = 0;
  wrap.setAttribute("role", "region");
  wrap.setAttribute("aria-label", "Course recommendations");
  const t = make("table", undefined, "courseTable");
  const h = make("thead"),
    tr = make("tr");
  for (const x of [
    "Course and catalog topics",
    "Preparation",
    "Degree match",
    "Actions",
  ]) {
    const th = make("th", x);
    th.scope = "col";
    tr.append(th);
  }
  h.append(tr);
  t.append(h);
  const body = make("tbody");
  for (const item of items) {
    const r = make("tr", undefined, "courseCard"),
      c = make("td");
    c.append(
      make("p", item.code, "courseCode"),
      make("h3", item.title),
      make("p", "Typical: " + item.offering_status.typical, "offering"),
    );
    const topics = make("div", undefined, "topicPills");
    for (const topic of (item.matched_skills || []).slice(0, 3))
      topics.append(make("span", topic.label));
    c.append(topics);
    const prep = make("td");
    prep.append(
      make(
        "span",
        item.readiness.label,
        "badge " + (item.readiness.status === "satisfied" ? "good" : "warn"),
      ),
    );
    if (item.display_group === "unlock")
      prep.append(
        make("p", "Goal relevance: " + item.relevance_tier, "displayTier"),
      );
    const req = make("td");
    req.append(
      make(
        "p",
        item.requirement_matches.length
          ? item.requirement_matches
              .map(
                (r) =>
                  r.title +
                  (r.status === "conditional" ? " (conditional)" : ""),
              )
              .join("; ")
          : last?.coverage.active_academic_plans.length
            ? "No supported match"
            : "Degree context not selected",
      ),
    );
    const a = make("td");
    a.append(action(item));
    r.append(c, prep, req, a);
    body.append(r);
    const extra = make("tr", undefined, "courseDetailRow"),
      cell = make("td");
    cell.colSpan = 4;
    cell.append(evidence(item));
    const feedback = make("div", undefined, "feedbackRow");
    feedback.append(make("small", "Useful for this goal?"));
    for (const [rating, text] of [
      ["useful", "Useful"],
      ["not-useful", "Not useful"],
      ["unsure", "Unsure"],
    ]) {
      const b = make("button", text);
      b.onclick = async () => {
        try {
          await api("feedback", {
            course_id: item.course_id,
            displayed_course_ids: Object.values(last.groups)
              .flat()
              .map((x) => x.course_id),
            rating,
            comment: "",
            corpus_sha256: last.versions.corpus,
          });
          notice(
            "Feedback recorded locally for future review. No live retraining.",
          );
        } catch (e) {
          notice(e.message);
        }
      };
      feedback.append(b);
    }
    cell.append(feedback);
    extra.append(cell);
    body.append(extra);
  }
  t.append(body);
  wrap.append(t);
  return wrap;
}
function renderGroups(data) {
  $("resultTitle").textContent =
    data.status === "clarification"
      ? "A little more direction helps."
      : "Your course starting points";
  $("resultNote").textContent = data.message;
  $("mode").textContent =
    data.method === "hybrid"
      ? "Words + meaning"
      : data.method === "semantic"
        ? "Meaning"
        : data.method === "learned"
          ? "Learned relevance"
          : "Words only";
  $("timing").textContent =
    data.timing_ms.total_server +
    " ms server processing" +
    (data.cache_hit ? " · cached response" : "");
  const box = $("groups");
  box.replaceChildren();
  for (const [key, [label, note]] of Object.entries(groupLabels)) {
    const section = make("section", undefined, "groupBlock");
    section.append(make("h3", label), make("p", note, "muted"));
    if (data.groups[key].length) section.append(table(data.groups[key]));
    else
      section.append(
        make(
          "p",
          key === "unlock"
            ? "No selected target has a verified missing prerequisite. Unknown preparation still needs review."
            : "No courses assigned to this group for the current request.",
          "groupEmpty",
        ),
      );
    box.append(section);
  }
  const cov = make("div", undefined, "coverageBox");
  cov.append(make("h3", "Coverage for this profile"));
  for (const note of [...data.coverage.warnings, ...data.coverage.notes])
    cov.append(make("p", note));
  $("coverage").replaceChildren(cov);
}
async function discover() {
  if (busy) return;
  read();
  busy = true;
  $("discover").disabled = true;
  $("discover").textContent = "Finding courses…";
  try {
    last = await api("recommend", state.profile);
    renderGroups(last);
    notice(
      "Results updated. Inspect preparation and source evidence before adding courses to a plan.",
    );
  } catch (e) {
    notice(e.message);
  } finally {
    busy = false;
    $("discover").disabled = false;
    $("discover").textContent = "Find courses";
  }
}
function renderShortlist() {
  const box = $("shortlistRows");
  box.replaceChildren();
  $("compareControls").replaceChildren();
  $("comparison").replaceChildren();
  if (!state.shortlist.length) {
    box.append(
      make(
        "p",
        "Save a course from Explore to start your shortlist.",
        "groupEmpty",
      ),
    );
    return;
  }
  const wrap = make("div", undefined, "tableWrap"),
    t = make("table", undefined, "shortlistTable"),
    head = make("tr");
  for (const x of ["Saved course", "Why I saved it", "Action"])
    head.append(make("th", x));
  t.append(head);
  for (const id of state.shortlist) {
    const c = byid[id];
    if (!c) continue;
    const row = make("tr"),
      a = make("td"),
      b = make("td"),
      d = make("td");
    a.append(make("p", c.code, "courseCode"), make("h3", c.title));
    const note = make("textarea");
    note.value = state.notes[id] || "";
    note.setAttribute("aria-label", "Reason for saving " + c.code);
    note.placeholder = "Questions for my advisor, interests, or next steps…";
    note.oninput = () => {
      state.notes[id] = note.value.slice(0, 2000);
      persist();
    };
    b.append(note);
    d.append(action({ course_id: id, code: c.code }));
    row.append(a, b, d);
    t.append(row);
  }
  wrap.append(t);
  box.append(wrap);
  if (state.shortlist.length >= 2) {
    for (let i = 0; i < 2; i++) {
      const label = make("label", i ? "Second course" : "First course"),
        s = make("select");
      s.id = "compare" + i;
      for (const id of state.shortlist) {
        const o = make("option", byid[id].code + " · " + byid[id].title);
        o.value = id;
        s.append(o);
      }
      s.selectedIndex = i;
      label.append(s);
      $("compareControls").append(label);
    }
    const b = make("button", "Compare courses", "saveButton");
    b.onclick = compare;
    $("compareControls").append(b);
  }
}
async function compare() {
  read();
  const ids = [$("compare0").value, $("compare1").value];
  if (ids[0] === ids[1]) return notice("Select two different courses.");
  try {
    const d = await api("compare", { ...state.profile, course_ids: ids });
    const wrap = make("div", undefined, "tableWrap"),
      t = make("table", undefined, "compareTable"),
      h = make("tr");
    h.append(make("th", "Compare"));
    for (const c of d.courses) h.append(make("th", c.code + " · " + c.title));
    t.append(h);
    for (const [label, fn] of [
      ["Preparation", (c) => make("p", c.readiness.label)],
      ["Prerequisite conditions", (c) => make("p", c.readiness.detail)],
      [
        "Typical offering",
        (c) =>
          make("p", c.offering_status.typical + " · availability unverified"),
      ],
      [
        "Degree match",
        (c) =>
          make(
            "p",
            c.requirement_matches.map((x) => x.title).join("; ") ||
              "No supported match",
          ),
      ],
      ["Course description", (c) => make("p", c.description)],
      ["Source evidence", evidence],
    ]) {
      const row = make("tr");
      row.append(make("th", label));
      for (const c of d.courses) {
        const cell = make("td");
        cell.append(fn(c));
        row.append(cell);
      }
      t.append(row);
    }
    wrap.append(t);
    $("comparison").replaceChildren(wrap);
  } catch (e) {
    notice(e.message);
  }
}
async function buildPathway() {
  read();
  try {
    const d = await api("pathway", {
      course_code: $("target").value.trim().toUpperCase(),
      completed_courses: state.profile.completed_courses,
      max_depth: 3,
    });
    function node(x, depth = 0) {
      const box = make("div", undefined, "pathNode");
      box.append(
        make(
          "h3",
          x.code
            ? x.code + (x.title ? " · " + x.title : "")
            : x.label ||
                (x.type === "unknown" ? "Needs verification" : x.type) ||
                "Condition",
        ),
      );
      if (x.status)
        box.append(
          make(
            "span",
            {
              completed: "Completed",
              satisfied: "Appears satisfied",
              missing: "Known prerequisites missing",
              unknown: "Needs verification",
              "unresolved-catalog-record": "Source record needs verification",
              "depth-limit": "Further checks needed",
              cycle: "Cycle needs review",
            }[x.status] || x.status,
            "badge " +
              (x.status === "completed" || x.status === "satisfied"
                ? "good"
                : "warn"),
          ),
        );
      if (x.detail) box.append(make("p", x.detail));
      if (x.evidence_refs) {
        const detail = make("details");
        detail.append(make("summary", "Source for this condition"));
        for (const ref of x.evidence_refs) detail.append(source(ref));
        box.append(detail);
      }
      const children = make("div", undefined, "pathChildren");
      for (const child of x.children || [])
        children.append(node(child, depth + 1));
      if (x.code && depth > 0 && (x.children || []).length) {
        const branch = make("details");
        branch.append(make("summary", "View preparation options"), children);
        box.append(branch);
      } else box.append(children);
      return box;
    }
    $("pathway").replaceChildren(make("p", d.note, "notice"), node(d.tree));
  } catch (e) {
    notice(e.message);
  }
}
function renderMap() {
  const id = $("topicFilter").value,
    s = skills.find((x) => x.id === id);
  $("mapRows").replaceChildren();
  if (!s) return;
  const rows = catalog.filter(
    (c) =>
      c.candidate &&
      s.patterns.some((p) =>
        (c.title + " " + c.description).toLowerCase().includes(p),
      ),
  );
  const wrap = make("div", undefined, "tableWrap"),
    t = make("table", undefined, "topicTable"),
    cols = make("colgroup"),
    head = make("thead"),
    h = make("tr"),
    body = make("tbody");
  wrap.tabIndex = 0;
  wrap.setAttribute("role", "region");
  wrap.setAttribute(
    "aria-label",
    "Catalog topics; scroll horizontally on smaller screens",
  );
  for (const x of ["Course", "Title", "Catalog evidence"]) {
    cols.append(make("col"));
    const th = make("th", x);
    th.scope = "col";
    h.append(th);
  }
  head.append(h);
  t.append(cols, head, body);
  for (const c of rows) {
    const row = make("tr");
    row.append(
      make("td", c.code),
      make("td", c.title),
      make("td", c.description),
    );
    body.append(row);
  }
  wrap.append(t);
  $("mapRows").append(
    make(
      "p",
      rows.length +
        " matching catalog records. Topics are literal hints, not reviewed predictions.",
    ),
    wrap,
  );
}
async function loadHow() {
  try {
    const [m, s, e] = await Promise.all([
      api("model-info"),
      api("coverage"),
      api("experiments"),
    ]);
    $("modelInfo").replaceChildren(
      make("p", m.mode),
      make("p", "Encoder: " + m.encoder + " · " + m.revision),
      make("p", m.context_weights.status),
      make("p", m.new_evaluation),
    );
    const wrap = make("div", undefined, "tableWrap"),
      t = make("table"),
      h = make("tr");
    for (const x of ["Source", "Version", "Academic use"])
      h.append(make("th", x));
    t.append(h);
    for (const ref of s.sources) {
      const row = make("tr");
      row.append(
        make("td", ref.document_id),
        make("td", ref.version),
        make(
          "td",
          ref.include_in_student_retrieval
            ? "Academic evidence"
            : "Development only · excluded",
        ),
      );
      t.append(row);
    }
    wrap.append(t);
    $("sourceInfo").replaceChildren(
      make(
        "p",
        s.report.recommendation_candidates +
          " eligible records from " +
          s.report.total_records +
          " supporting records; " +
          s.rule_count +
          " selected academic mappings.",
      ),
      wrap,
    );
    $("experiments").replaceChildren(
      make("p", e.new_final_test),
      make(
        "p",
        "Original v1/v2 results remain historical. No new benchmark quality claim is made.",
      ),
    );
    if (e.new_benchmark.query_count)
      $("experiments").append(
        make(
          "p",
          e.new_benchmark.query_count +
            " new goal prompts prepared; judgments await independent review.",
        ),
      );
  } catch (e) {
    notice(e.message);
  }
}
function originalProfile(old) {
  const next = fresh();
  next.profile.goal_text = old.goal || "";
  next.profile.completed_courses = (old.completed || []).map((code) => ({
    code,
    status: "completed",
    grade: null,
    term: null,
    topic: null,
  }));
  next.shortlist = (old.shortlist || [])
    .map((id) => catalog.find((c) => c.legacy_id === id)?.id)
    .filter(Boolean);
  next.profile.preferences.term = old.term || null;
  next.profile.method = ["hybrid", "semantic", "lexical"].includes(old.method)
    ? old.method
    : "hybrid";
  next.profile.academic_plans = (
    old.major === "ECE + CS" ? ["ECE", "CS"] : [old.major || "CS"]
  ).map((program) => ({
    program,
    degree: program === "ECE" ? "BSE" : "BS",
    entry_year: old.year || null,
    entry_term: "Fall",
    requirement_plan_id: null,
    concentration: null,
  }));
  return next;
}
function exportCsv() {
  const safe = (x) => {
    let s = String(x || "");
    if (/^[=+@-]/.test(s)) s = "'" + s;
    return '"' + s.replaceAll('"', '""') + '"';
  };
  const lines = [["Course", "Title", "Reason saved", "Catalog source"]];
  for (const id of state.shortlist) {
    const c = byid[id];
    lines.push([c.code, c.title, state.notes[id] || "", c.source.id]);
  }
  download(
    "duke-course-shortlist.csv",
    lines.map((r) => r.map(safe).join(",")).join("\r\n"),
    "text/csv",
  );
}
function exportSummary() {
  let text =
    "Duke Course Compass advising summary\n\nGoal: " +
    state.profile.goal_text +
    "\n\n";
  for (const id of state.shortlist) {
    const c = byid[id];
    text +=
      c.code +
      " · " +
      c.title +
      "\n" +
      (state.notes[id] || "No note added.") +
      "\nTypical offering: " +
      c.typical +
      " (not verified availability)\nSource: " +
      c.source.id +
      "\n\n";
  }
  text +=
    "Verify prerequisites, grades, credits, current availability and degree applicability with an advisor. No complete degree audit.";
  download("duke-advising-summary.txt", text, "text/plain");
}
async function init() {
  try {
    [taxonomy, { courses: catalog }, modelInfo, { skills }] = await Promise.all(
      [api("taxonomy"), api("catalog"), api("model-info"), api("skills")],
    );
    byid = Object.fromEntries(catalog.map((c) => [c.id, c]));
    bycode = Object.fromEntries(catalog.map((c) => [c.code, c]));
    options($("category"), taxonomy.career_categories, "No career category");
    options($("industry"), taxonomy.industries, "No industry context");
    options($("topicFilter"), skills);
    try {
      const saved = JSON.parse(localStorage.getItem(KEY) || "null");
      if (
        saved?.schema_version === 2 &&
        saved.profile &&
        Array.isArray(saved.shortlist) &&
        Array.isArray(saved.profile.completed_courses)
      )
        state = {
          ...fresh(),
          ...saved,
          profile: { ...fresh().profile, ...saved.profile },
          notes: saved.notes || {},
        };
    } catch {}
    state.shortlist = state.shortlist.filter((id) => byid[id]);
    $("method").querySelector("[value=selected]").disabled = !modelInfo.reviewed_selection_available;
    if (state.profile.method === "selected" && !modelInfo.reviewed_selection_available) state.profile.method = "hybrid";
    if (!localStorage.getItem(KEY) && modelInfo.reviewed_selection_available) state.profile.method = "selected";
    if (!modelInfo.trained_ranker_available) {
      $("method").querySelector("[value=learned]").disabled = true;
      if (state.profile.method === "learned") state.profile.method = "hybrid";
    }
    if (!modelInfo.semantic_available) {
      state.profile.method = "lexical";
      for (const o of $("method").options)
        if (o.value !== "lexical") o.disabled = true;
      notice(
        "Semantic index unavailable; using the explicit words-only baseline.",
      );
    }
    hydrate();
    for (const b of document.querySelectorAll("nav button"))
      b.onclick = () => view(b.dataset.view);
    $("category").onchange = () => {
      state.profile.role_id = null;
      roles();
      read();
      notice(
        "Career context updated. Your goal text was kept; choose a role if useful.",
      );
    };
    $("role").onchange = read;
    $("industry").onchange = read;
    $("goal").oninput = read;
    $("term").onchange = read;
    $("method").onchange = read;
    $("graduate").onchange = read;
    $("replaceGoal").onclick = () => {
      $("goal").value = $("suggestionText").textContent;
      read();
    };
    $("courseSearch").oninput = search;
    $("discover").onclick = discover;
    $("addPlan").onclick = () => {
      if (state.profile.academic_plans.length >= 4)
        return notice("Up to four separate academic plans supported.");
      state.profile.academic_plans.push({
        program: "CS",
        degree: "BS",
        concentration: null,
        entry_year: 2026,
        entry_term: "Fall",
        requirement_plan_id: null,
      });
      renderPlans();
      persist();
    };
    $("buildPathway").onclick = buildPathway;
    $("topicFilter").onchange = renderMap;
    $("exportCsv").onclick = exportCsv;
    $("exportSummary").onclick = exportSummary;
    $("exportProfile").onclick = () => {
      read();
      download(
        "duke-compass-profile-v2.json",
        JSON.stringify(state, null, 2),
        "application/json",
      );
    };
    $("importProfile").onchange = async (e) => {
      try {
        const file = e.target.files[0];
        if (!file || file.size > 100000)
          throw Error("Choose a profile JSON smaller than 100 KB");
        let imported = JSON.parse(await file.text());
        if (
          !imported.schema_version &&
          Array.isArray(imported.completed) &&
          Array.isArray(imported.shortlist)
        )
          imported = originalProfile(imported);
        if (
          imported.schema_version !== 2 ||
          !imported.profile ||
          !Array.isArray(imported.shortlist)
        )
          throw Error("Use a version 2 profile export.");
        const checked = await api("profile/validate", imported.profile);
        state = {
          schema_version: 2,
          profile: checked,
          shortlist: imported.shortlist.filter((id) => byid[id]),
          notes: Object.fromEntries(
            Object.entries(imported.notes || {})
              .filter(([id, note]) => byid[id] && typeof note === "string")
              .map(([id, note]) => [id, note.slice(0, 2000)]),
          ),
        };
        hydrate();
        persist();
        notice("Profile imported. Find courses again to refresh results.");
      } catch (err) {
        notice(err.message);
      }
    };
    if (!localStorage.getItem(KEY)) {
      $("migration").hidden = false;
      $("migrate").hidden = !localStorage.getItem(OLD);
    }
    $("dismissMigration").onclick = () => {
      $("migration").hidden = true;
      persist();
    };
    $("migrate").onclick = () => {
      try {
        const old = JSON.parse(localStorage.getItem(OLD));
        state = fresh();
        state.profile.goal_text = old.goal || "";
        state.profile.completed_courses = (old.completed || []).map((code) => ({
          code,
          status: "completed",
          grade: null,
          term: null,
          topic: null,
        }));
        state.shortlist = (old.shortlist || [])
          .map((id) => catalog.find((c) => c.legacy_id === id)?.id)
          .filter(Boolean);
        state.profile.preferences.term = old.term || null;
        state.profile.method = ["hybrid", "semantic", "lexical"].includes(
          old.method,
        )
          ? old.method
          : "hybrid";
        state.profile.academic_plans = (
          old.major === "ECE + CS" ? ["ECE", "CS"] : [old.major || "CS"]
        ).map((program) => ({
          program,
          degree: program === "ECE" ? "BSE" : "BS",
          entry_year: old.year || null,
          entry_term: "Fall",
          requirement_plan_id: null,
          concentration: null,
        }));
        hydrate();
        persist();
        $("migration").hidden = true;
        notice(
          "Copied the original profile. The original browser key is unchanged.",
        );
      } catch (e) {
        notice("Could not migrate that profile: " + e.message);
      }
    };
    for (const c of catalog.filter((c) => c.candidate)) {
      const o = make("option");
      o.value = c.code;
      o.label = c.title;
      $("targetOptions").append(o);
    }
    $("boot").hidden = true;
    $("exploreView").hidden = false;
  } catch (e) {
    $("boot").textContent = "Could not load the app: " + e.message;
  }
}
init();
