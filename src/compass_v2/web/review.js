/* AI-generated local annotation UI. Null stays unknown; source text is textContent only. */
const $ = (id) => document.getElementById(id),
  make = (tag, text) => {
    const x = document.createElement(tag);
    if (text !== undefined) x.textContent = text;
    return x;
  };
let packet = null,
  skills = [];
const key = () => `duke-review-v3-${$("task").value}-${$("split").value}`;
function draft() {
  if (packet) localStorage.setItem(key(), JSON.stringify(packet));
}
function rows() {
  return packet?.queries || packet?.courses || [];
}
function progress() {
  let done = 0,
    total = 0;
  for (const row of rows()) {
    const labels =
      packet.task === "relevance"
        ? row.judgments.map((j) => j.grade)
        : Object.values(row.labels);
    total += labels.length;
    done += labels.filter((x) => x !== null).length;
  }
  $("progress").textContent =
    done + " of " + total + " labels supplied. Remaining labels are unknown.";
}
function gradeSelect(value, values, callback, label) {
  const s = make("select");
  s.setAttribute("aria-label", label);
  for (const [v, t] of values) {
    const o = make("option", t);
    o.value = v;
    s.append(o);
  }
  s.value = value === null ? "" : String(value);
  s.onchange = () => {
    callback(s.value === "" ? null : Number(s.value));
    draft();
    progress();
  };
  return s;
}
function render() {
  const row = rows()[Number($("record").value) || 0];
  $("recordInfo").replaceChildren();
  $("judgments").replaceChildren();
  if (!row) return;
  if (packet.task === "relevance") {
    $("recordInfo").append(
      make("h2", row.profile.goal_text),
      make("p", "Family: " + row.family_id + " · " + row.split),
    );
    for (const j of row.judgments) {
      const card = make("section");
      card.className = "panel";
      card.append(
        make("h3", j.code + " · " + j.title),
        make("p", j.description),
        make("small", j.source.id),
      );
      const label = make("label", "Relevance grade");
      label.append(
        gradeSelect(
          j.grade,
          [
            ["", "Unreviewed / unknown"],
            ["3", "3 · directly teaches core goal skills"],
            ["2", "2 · useful supporting knowledge"],
            ["1", "1 · tangential"],
            ["0", "0 · explicitly irrelevant"],
          ],
          (value) => (j.grade = value),
          "Relevance for " + j.code,
        ),
      );
      const comment = make("textarea");
      comment.rows = 2;
      comment.placeholder = "Reason, uncertainty or source concern";
      comment.value = j.reviewer_comment || "";
      comment.setAttribute("aria-label", "Review comment for " + j.code);
      comment.oninput = () => {
        j.reviewer_comment = comment.value.slice(0, 2000);
        draft();
      };
      card.append(label, comment);
      $("judgments").append(card);
    }
  } else {
    $("recordInfo").append(
      make("h2", row.code + " · " + row.title),
      make("p", row.description),
      make("small", row.source.id),
    );
    const t = make("table"),
      h = make("tr");
    h.append(make("th", "Skill"), make("th", "Does this course teach it?"));
    t.append(h);
    for (const skill of skills) {
      const tr = make("tr"),
        cell = make("td");
      cell.append(
        gradeSelect(
          row.labels[skill.id],
          [
            ["", "Unknown / not reviewed"],
            ["1", "Yes · supported by course evidence"],
            ["0", "No · explicitly reviewed absent"],
          ],
          (value) => (row.labels[skill.id] = value),
          skill.label,
        ),
      );
      tr.append(make("td", skill.label), cell);
      t.append(tr);
    }
    const wrap = make("div");
    wrap.className = "tableWrap";
    wrap.append(t);
    $("judgments").append(wrap);
  }
  progress();
}
async function load() {
  try {
    const response = await fetch(
      "/api/v2/review/packet?task=" +
        $("task").value +
        "&split=" +
        $("split").value,
    );
    packet = await response.json();
    if (!response.ok) throw Error(packet.detail);
    const saved = JSON.parse(localStorage.getItem(key()) || "null");
    if (saved?.corpus_sha256 === packet.corpus_sha256) packet = saved;
    $("record").replaceChildren();
    rows().forEach((r, i) => {
      const o = make(
        "option",
        i + 1 + " · " + (r.profile?.goal_text || r.code + " · " + r.title),
      );
      o.value = i;
      $("record").append(o);
    });
    render();
    $("reviewNotice").textContent =
      "Loaded ungraded packet. Local draft labels, if any, restored.";
  } catch (e) {
    $("reviewNotice").textContent = e.message;
  }
}
function compact() {
  if (!packet) throw Error("Load a packet first");
  const reviewer = $("reviewer").value.trim();
  if (!reviewer) throw Error("Enter the actual reviewer name");
  const out = {
    schema_version: 1,
    task: packet.task,
    split: packet.split,
    corpus_sha256: packet.corpus_sha256,
    reviewer: { name: reviewer, role: $("reviewerRole").value },
    independent_test_reviewer: $("independent").checked,
    family_grouping_reviewed: $("familyReviewed").checked,
  };
  if (packet.task === "relevance")
    out.queries = packet.queries.map((q) => ({
      id: q.id,
      judgments: q.judgments.map((j) => ({
        course_id: j.course_id,
        grade: j.grade,
        reviewer_comment: j.reviewer_comment || "",
      })),
    }));
  else
    out.courses = packet.courses.map((c) => ({
      course_id: c.course_id,
      labels: c.labels,
    }));
  return out;
}
$("load").onclick = load;
$("record").onchange = render;
$("previous").onclick = () => {
  $("record").value = Math.max(0, Number($("record").value) - 1);
  render();
};
$("next").onclick = () => {
  $("record").value = Math.min(
    rows().length - 1,
    Number($("record").value) + 1,
  );
  render();
};
$("export").onclick = () => {
  try {
    const data = compact(),
      url = URL.createObjectURL(
        new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
      );
    const a = make("a");
    a.href = url;
    a.download = `duke-${data.task}-${data.split}-review.json`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 500);
  } catch (e) {
    $("reviewNotice").textContent = e.message;
  }
};
$("import").onclick = async () => {
  try {
    const r = await fetch("/api/v2/review/import", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(compact()),
    });
    const data = await r.json();
    if (!r.ok) throw Error(data.detail);
    $("reviewNotice").textContent =
      "Imported " +
      data.counts.reviewed +
      " actual labels; " +
      data.counts.unreviewed +
      " remain unknown. No training or test evaluation occurred.";
  } catch (e) {
    $("reviewNotice").textContent = e.message;
  }
};
fetch("/api/v2/skills")
  .then((r) => r.json())
  .then((d) => (skills = d.skills))
  .catch((e) => ($("reviewNotice").textContent = e.message));
