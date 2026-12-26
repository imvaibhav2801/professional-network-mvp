"use client";
import SaveSearchButton from "@/components/SaveSearchButton";
import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import AppHeader from "@/components/AppHeader";
import { api, getToken, signInUrl } from "@/lib/api";

type Job = { id: number; title: string; company: string; location: string; employment_type: string; workplace_type: string; description: string; skills: string[]; apply_url: string; created_at: string };
type Application = { id: number; job_id: number; job_title: string; company: string; status: string; created_at: string };
type Posted = { id: number; title: string; company: string; is_active: boolean; created_at: string };
type Applicant = { id: number; candidate_id: number; name: string; headline: string; location: string; cover_note: string; status: string; created_at: string };
type Tab = "find" | "applications" | "posted";

const EMPLOYMENT = ["Full-time", "Part-time", "Contract", "Freelance", "Internship"];
const WORKPLACE = ["On-site", "Hybrid", "Remote"];
const STATUS_LABEL: Record<string, string> = { submitted: "Sent", reviewing: "In review", shortlisted: "Shortlisted", rejected: "Not selected", hired: "Hired" };
const STATUS_TONE: Record<string, string> = { submitted: "bg-surface-2 text-soft", reviewing: "bg-surface-2 text-soft", shortlisted: "bg-emerald-50 text-emerald-800", rejected: "bg-rose-50 text-rose-800", hired: "bg-emerald-100 text-emerald-900" };
const field = "mt-1.5 w-full rounded-lg border border-line bg-surface px-3 py-2.5 text-sm outline-none";

function posted(iso: string) {
  const d = new Date(iso.endsWith("Z") || iso.includes("+") ? iso : iso + "Z");
  const days = Math.floor((Date.now() - d.getTime()) / 86400000);
  return days <= 0 ? "Posted today" : days === 1 ? "Posted yesterday" : days < 30 ? `Posted ${days} days ago` : `Posted ${d.toLocaleDateString()}`;
}

export default function JobsPage() {
  const [tab, setTab] = useState<Tab>("find");
  const [signedIn, setSignedIn] = useState(false);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [q, setQ] = useState("");
  const [where, setWhere] = useState("");
  const [kind, setKind] = useState("");
  const [selected, setSelected] = useState<number | null>(null);
  const [applications, setApplications] = useState<Application[]>([]);
  const [applying, setApplying] = useState(false);
  const [cover, setCover] = useState("");
  const [resumeFile, setResumeFile] = useState<File | null>(null);
  const [interviewFor, setInterviewFor] = useState<number | null>(null);
  const [interviewAt, setInterviewAt] = useState("");
  const [interviewUrl, setInterviewUrl] = useState("");
  const [interviewNotes, setInterviewNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const [mine, setMine] = useState<Posted[]>([]);
  const [openJob, setOpenJob] = useState<number | null>(null);
  const [applicants, setApplicants] = useState<Applicant[] | null>(null);
  const [posting, setPosting] = useState(false);
  const [form, setForm] = useState({ title: "", company: "", location: "", employment_type: "Full-time", workplace_type: "Hybrid", description: "", skills: "", apply_url: "" });

  const search = useCallback(async (query: string, location: string, type: string) => {
    setError("");
    try {
      const params = new URLSearchParams({ limit: "100" });
      if (query.trim()) params.set("q", query.trim());
      if (location.trim()) params.set("location", location.trim());
      if (type) params.set("employment_type", type);
      const rows = await api<Job[]>(`/professional/jobs?${params}`, { auth: !!getToken() });
      setJobs(rows);
      setSelected((current) => (rows.some((j) => j.id === current) ? current : null));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load jobs.");
    }
    setLoaded(true);
  }, []);

  const loadMine = useCallback(async () => {
    if (!getToken()) return;
    try {
      const [apps, postedJobs] = await Promise.all([api<Application[]>("/ecosystem/applications/mine"), api<Posted[]>("/professional/jobs/mine")]);
      setApplications(apps);
      setMine(postedJobs);
    } catch {
      /* the Find tab still works; these tabs show their own empty state */
    }
  }, []);

  useEffect(() => {
    setSignedIn(!!getToken());
    const initial = new URLSearchParams(window.location.search).get("q") || "";
    setQ(initial);
    search(initial, "", "");
    loadMine();
  }, [search, loadMine]);

  // Typing filters the list after a short pause, so there is no Search button to remember.
  useEffect(() => {
    if (!loaded) return;
    const timer = window.setTimeout(() => search(q, where, kind), 300);
    return () => window.clearTimeout(timer);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q, where, kind]);

  const appliedTo = useMemo(() => new Map(applications.map((a) => [a.job_id, a])), [applications]);
  const job = jobs.find((j) => j.id === selected) || null;

  function choose(id: number) {
    setSelected(id);
    setApplying(false);
    setCover("");
    setResumeFile(null);
    setNote("");
  }

  async function apply() {
    if (!job) return;
    if (resumeFile && (resumeFile.size > 8_000_000 || !["application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"].includes(resumeFile.type))) {
      setError("Resume must be a PDF or DOCX file under 8 MB.");
      return;
    }
    if (!getToken()) { window.location.href = signInUrl(); return; }
    setBusy(true);
    setError("");
    try {
      const params = cover.trim() ? `?cover_note=${encodeURIComponent(cover.trim())}` : "";
      const created = await api<{ id: number }>(`/ecosystem/jobs/${job.id}/applications${params}`, { method: "POST" });
      let resumeError = "";
      if (resumeFile) {
        const dataUrl = await new Promise<string>((resolve, reject) => {
          const reader = new FileReader();
          reader.onload = () => typeof reader.result === "string" ? resolve(reader.result) : reject(new Error("Could not read resume."));
          reader.onerror = () => reject(new Error("Could not read resume."));
          reader.readAsDataURL(resumeFile);
        });
        try {
          await api(`/ecosystem/applications/${created.id}/resume`, { method: "POST", body: { data_url: dataUrl, filename: resumeFile.name } });
        } catch (uploadError) {
          resumeError = uploadError instanceof Error ? uploadError.message : "Resume upload failed.";
        }
      }
      setApplying(false);
      setCover("");
      setResumeFile(null);
      setNote(`Your application for ${job.title} was sent to ${job.company}.${resumeFile && !resumeError ? " Your resume was attached." : ""}${resumeError ? " Your application was sent, but the resume could not be attached: " + resumeError : ""} Track it under My applications.`);
      await loadMine();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not send your application.");
    }
    setBusy(false);
  }

  async function showApplicants(id: number) {
    setOpenJob(openJob === id ? null : id);
    setApplicants(null);
    if (openJob === id) return;
    try { setApplicants(await api<Applicant[]>(`/ecosystem/jobs/${id}/applications`)); } catch (e) { setApplicants([]); setError(e instanceof Error ? e.message : "Could not load applicants."); }
  }

  async function decide(applicationId: number, status: string) {
    const before = applicants;
    setApplicants((rows) => (rows || []).map((a) => (a.id === applicationId ? { ...a, status } : a)));
    try { await api(`/ecosystem/applications/${applicationId}?status=${status}`, { method: "PATCH" }); } catch (e) { setApplicants(before); setError(e instanceof Error ? e.message : "Could not update this application."); }
  }

  async function publish(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api("/professional/jobs", { method: "POST", body: { ...form, location: form.location.trim() || "Remote", skills: form.skills.split(",").map((s) => s.trim()).filter(Boolean) } });
      setForm({ title: "", company: "", location: "", employment_type: "Full-time", workplace_type: "Hybrid", description: "", skills: "", apply_url: "" });
      setPosting(false);
      setNote("Your job is live. Applications will appear under Jobs I posted.");
      await Promise.all([search(q, where, kind), loadMine()]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not post this job.");
    }
    setBusy(false);
  }

  const tabs: [Tab, string][] = [["find", "Find jobs"], ["applications", `My applications${applications.length ? ` (${applications.length})` : ""}`], ["posted", `Jobs I posted${mine.length ? ` (${mine.length})` : ""}`]];

  const detail = job && (
    <article className="rounded-2xl border border-line bg-surface p-5 sm:p-6">
      <h2 className="text-xl font-semibold tracking-tight">{job.title}</h2>
      <a href={`/jobs/${job.id}`} className="mt-1 inline-block text-xs font-semibold text-accent-ink underline">Open shareable page</a>
      <p className="mt-1 text-sm font-medium text-soft">{job.company}</p>
      <p className="mt-1 text-xs text-muted">{[job.location, job.workplace_type, job.employment_type].filter(Boolean).join(" · ")} · {posted(job.created_at)}</p>
      <div className="mt-4 flex flex-wrap items-center gap-2">
        {appliedTo.has(job.id) ? (
          <span className="rounded-lg bg-emerald-50 px-4 py-2.5 text-xs font-semibold text-emerald-800">✓ Applied · {STATUS_LABEL[appliedTo.get(job.id)!.status] || appliedTo.get(job.id)!.status}</span>
        ) : (
          <button onClick={() => (getToken() ? setApplying(true) : (window.location.href = signInUrl()))} className="rounded-lg bg-accent-grad px-5 py-2.5 text-xs font-semibold text-white">Apply on Crosslore</button>
        )}
        {job.apply_url && /^https?:\/\//i.test(job.apply_url) && <a href={job.apply_url} target="_blank" rel="noopener noreferrer nofollow" className="rounded-lg border border-line px-4 py-2.5 text-xs font-semibold text-accent-ink">Company site ↗</a>}
      </div>
      {applying && !appliedTo.has(job.id) && (
        <div className="mt-4 rounded-xl border border-line bg-surface-2 p-4">
          <label className="block text-xs font-semibold text-soft">Add a note for {job.company} <span className="font-normal text-muted">(optional)</span>
            <textarea value={cover} onChange={(e) => setCover(e.target.value)} maxLength={3000} rows={4} placeholder="Why this role interests you, in a few lines. Your Crosslore profile is sent with it." className={field} />
          </label>
          <label className="mt-3 block text-xs font-semibold text-soft">Resume <span className="font-normal text-muted">(optional · PDF or DOCX · max 8 MB)</span>
            <input type="file" accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document" onChange={(e) => setResumeFile(e.target.files?.[0] || null)} className="mt-1.5 block w-full text-xs" />
            {resumeFile && <span className="mt-1 block text-xs text-muted">{resumeFile.name}</span>}
          </label>
          <div className="mt-3 flex gap-2"><button disabled={busy} onClick={apply} className="rounded-lg bg-accent-grad px-5 py-2.5 text-xs font-semibold text-white disabled:opacity-50">{busy ? "Sending…" : "Send application"}</button><button onClick={() => setApplying(false)} className="rounded-lg border border-line px-4 py-2.5 text-xs font-semibold">Cancel</button></div>
        </div>
      )}
      <h3 className="mt-6 text-sm font-semibold">About the role</h3>
      <p className="mt-2 whitespace-pre-wrap text-sm leading-7 text-soft">{job.description}</p>
      {job.skills.length > 0 && <><h3 className="mt-6 text-sm font-semibold">Skills</h3><div className="mt-2 flex flex-wrap gap-2">{job.skills.map((s) => <span key={s} className="rounded-full bg-surface-2 px-3 py-1.5 text-xs text-soft">{s}</span>)}</div></>}
    </article>
  );

  return (
    <div className="cl-shell min-h-screen text-ink">
      <AppHeader active="/jobs" />
      <main className="mx-auto max-w-6xl px-4 py-6">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div><h1 className="text-2xl font-semibold tracking-tight">Jobs</h1><p className="mt-1 text-sm text-muted">Roles shared by Crosslore members. Apply with your profile in two clicks.</p></div>
          <div className="flex gap-2"><a href="/opportunities" className="rounded-lg border border-line bg-surface px-4 py-2.5 text-xs font-semibold text-accent-ink">Competitions &amp; grants</a><button onClick={() => { if (!getToken()) { window.location.href = signInUrl(); return; } setTab("posted"); setPosting(true); }} className="rounded-lg bg-accent-grad px-4 py-2.5 text-xs font-semibold text-white">＋ Post a job</button></div>
        </div>
        {signedIn && <div className="cl-tabs mt-4" role="tablist">{tabs.map(([k, l]) => <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)} className="cl-tab">{l}</button>)}</div>}
        {error && <p role="alert" className="mt-3 rounded-lg border border-line bg-surface-2 p-3 text-sm">{error}</p>}
        {note && <p role="status" className="mt-3 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-900">{note}</p>}

        {tab === "find" && (
          <>
            <div className="mt-4 grid gap-2 rounded-2xl border border-line bg-surface p-3 sm:grid-cols-[1fr_220px]">
              <input value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search jobs" placeholder="Title, company or skill" className="h-11 rounded-lg border border-line bg-surface-2 px-3 text-sm outline-none" />
              <input value={where} onChange={(e) => setWhere(e.target.value)} aria-label="Location" placeholder="City or Remote" className="h-11 rounded-lg border border-line bg-surface-2 px-3 text-sm outline-none" />
              <div className="flex flex-wrap gap-2 sm:col-span-2" role="group" aria-label="Job type">{["", ...EMPLOYMENT].map((t) => <button key={t || "all"} aria-pressed={kind === t} onClick={() => setKind(t)} className={`rounded-full border px-3 py-1.5 text-xs font-semibold ${kind === t ? "border-ink bg-ink text-white" : "border-line text-soft"}`}>{t || "All types"}</button>)}</div>
              <div className="sm:col-span-2"><SaveSearchButton type="jobs" query={q} location={where} /></div>
            </div>
            <div className="mt-4 grid items-start gap-4 lg:grid-cols-[380px_minmax(0,1fr)]">
              <div className="space-y-2">
                {!loaded && Array.from({ length: 4 }).map((_, i) => <div key={i} className="h-24 animate-pulse rounded-2xl bg-white/70" />)}
                {loaded && jobs.map((j) => (
                  <div key={j.id}>
                    <button onClick={() => choose(j.id)} aria-pressed={selected === j.id} className={`block w-full rounded-2xl border bg-surface p-4 text-left transition hover:shadow-sm ${selected === j.id ? "border-ink" : "border-line"}`}>
                      <span className="flex items-start justify-between gap-2"><b className="text-sm font-semibold">{j.title}</b>{appliedTo.has(j.id) && <span className="shrink-0 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-bold text-emerald-800">Applied</span>}</span>
                      <span className="mt-0.5 block text-sm text-soft">{j.company}</span>
                      <span className="mt-1 block text-xs text-muted">{[j.location, j.workplace_type, j.employment_type].filter(Boolean).join(" · ")}</span>
                      <span className="mt-1 block text-xs text-muted">{posted(j.created_at)}</span>
                    </button>
                    {/* On a phone the role opens right under the row that was tapped. */}
                    {selected === j.id && <div className="mt-2 lg:hidden">{detail}</div>}
                  </div>
                ))}
                {loaded && !jobs.length && !error && <p className="rounded-2xl border border-dashed border-line bg-surface p-8 text-center text-sm text-muted">{q || where || kind ? "No jobs match that search. Try a broader word or clear a filter." : "No open roles yet. Be the first to post one."}</p>}
              </div>
              <div className="hidden lg:block lg:sticky lg:top-[78px]">{detail || (loaded && jobs.length > 0 && <p className="rounded-2xl border border-dashed border-line bg-surface p-10 text-center text-sm text-muted">Select a job to read about the role and apply.</p>)}</div>
            </div>
          </>
        )}

        {tab === "applications" && (
          <div className="mt-4 space-y-2">
            {applications.map((a) => (
              <article key={a.id} className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-line bg-surface p-4">
                <div className="min-w-0"><b className="block text-sm font-semibold">{a.job_title}</b><span className="text-sm text-soft">{a.company}</span><span className="block text-xs text-muted">Applied {new Date(a.created_at.endsWith("Z") ? a.created_at : a.created_at + "Z").toLocaleDateString()}</span></div>
                <span className={`rounded-full px-3 py-1.5 text-xs font-semibold ${STATUS_TONE[a.status] || "bg-surface-2 text-soft"}`}>{STATUS_LABEL[a.status] || a.status}</span>
              </article>
            ))}
            {!applications.length && <p className="rounded-2xl border border-dashed border-line bg-surface p-8 text-center text-sm text-muted">You haven't applied to anything yet. <button onClick={() => setTab("find")} className="font-semibold text-accent-ink underline">Browse open roles</button></p>}
          </div>
        )}

        {tab === "posted" && (
          <div className="mt-4 space-y-3">
            {posting ? (
              <form onSubmit={publish} className="grid gap-4 rounded-2xl border border-line bg-surface p-5 sm:grid-cols-2">
                <h2 className="text-[1rem] font-semibold sm:col-span-2">Post a job</h2>
                <label className="text-xs font-semibold text-soft">Job title<input required maxLength={180} value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} className={field} /></label>
                <label className="text-xs font-semibold text-soft">Company<input required maxLength={160} value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })} className={field} /></label>
                <label className="text-xs font-semibold text-soft">Location<input maxLength={160} value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} placeholder="City, or leave empty for Remote" className={field} /></label>
                <div className="grid grid-cols-2 gap-3">
                  <label className="text-xs font-semibold text-soft">Type<select value={form.employment_type} onChange={(e) => setForm({ ...form, employment_type: e.target.value })} className={field}>{EMPLOYMENT.map((x) => <option key={x}>{x}</option>)}</select></label>
                  <label className="text-xs font-semibold text-soft">Workplace<select value={form.workplace_type} onChange={(e) => setForm({ ...form, workplace_type: e.target.value })} className={field}>{WORKPLACE.map((x) => <option key={x}>{x}</option>)}</select></label>
                </div>
                <label className="text-xs font-semibold text-soft sm:col-span-2">About the role<textarea required minLength={20} maxLength={8000} rows={6} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className={field} /></label>
                <label className="text-xs font-semibold text-soft">Skills <span className="font-normal text-muted">(comma separated)</span><input value={form.skills} onChange={(e) => setForm({ ...form, skills: e.target.value })} placeholder="Python, SQL, Leadership" className={field} /></label>
                <label className="text-xs font-semibold text-soft">Company application page <span className="font-normal text-muted">(optional)</span><input type="url" maxLength={1000} value={form.apply_url} onChange={(e) => setForm({ ...form, apply_url: e.target.value })} placeholder="https://" className={field} /></label>
                <div className="flex gap-2 sm:col-span-2"><button disabled={busy} className="rounded-lg bg-accent-grad px-5 py-2.5 text-xs font-semibold text-white disabled:opacity-50">{busy ? "Posting…" : "Post job"}</button><button type="button" onClick={() => setPosting(false)} className="rounded-lg border border-line px-4 py-2.5 text-xs font-semibold">Cancel</button></div>
              </form>
            ) : (
              <button onClick={() => setPosting(true)} className="rounded-lg border border-line bg-surface px-4 py-2.5 text-xs font-semibold text-accent-ink">＋ Post a job</button>
            )}
            {mine.map((m) => (
              <article key={m.id} className="rounded-2xl border border-line bg-surface p-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div><b className="block text-sm font-semibold">{m.title}</b><span className="text-sm text-soft">{m.company}</span><span className="block text-xs text-muted">{posted(m.created_at)}{m.is_active ? "" : " · Closed"}</span></div>
                  <button onClick={() => showApplicants(m.id)} aria-expanded={openJob === m.id} className="rounded-lg border border-line px-4 py-2 text-xs font-semibold text-accent-ink">{openJob === m.id ? "Hide applicants" : "View applicants"}</button>
                </div>
                {openJob === m.id && (
                  <div className="mt-3 space-y-2 border-t border-line pt-3">
                    {applicants === null && <p className="text-xs text-muted">Loading applicants…</p>}
                    {applicants?.length === 0 && <p className="text-xs text-muted">No applications yet.</p>}
                    {applicants?.map((a) => (
                      <div key={a.id} className="rounded-xl bg-surface-2 p-3">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="min-w-0"><b className="text-sm">{a.name}</b><p className="text-xs text-muted">{[a.headline, a.location].filter(Boolean).join(" · ")}</p></div>
                          <select aria-label={`Status for ${a.name}`} value={a.status === "submitted" ? "" : a.status} onChange={(e) => e.target.value && decide(a.id, e.target.value)} className="rounded-lg border border-line bg-surface px-2 py-1.5 text-xs font-semibold"><option value="">New</option><option value="reviewing">In review</option><option value="shortlisted">Shortlisted</option><option value="hired">Hired</option><option value="rejected">Not selected</option></select>
                        </div>
                        {a.cover_note && <p className="mt-2 whitespace-pre-wrap text-sm text-soft">{a.cover_note}</p>}
                        <div className="mt-2 flex flex-wrap gap-3">
                          <a href={`/messages?to=${a.candidate_id}`} className="inline-block text-xs font-semibold text-accent-ink underline">Message {a.name.split(" ")[0]}</a>
                          <button type="button" onClick={async () => { try { const r = await api<{download_url:string}>(`/ecosystem/applications/${a.id}/resume`); window.location.assign(r.download_url); } catch (e) { setError(e instanceof Error ? e.message : "No resume is available."); } }} className="text-xs font-semibold text-accent-ink underline">View resume</button>
                          <button type="button" onClick={() => { setInterviewFor(interviewFor === a.id ? null : a.id); setInterviewAt(""); setInterviewUrl(""); setInterviewNotes(""); }} className="text-xs font-semibold text-accent-ink underline">Schedule interview</button>
                        </div>
                        {interviewFor === a.id && <form onSubmit={async (e) => { e.preventDefault(); if (!interviewAt) return; try { await api(`/ecosystem/applications/${a.id}/interviews`, { method: "POST", body: { starts_at: new Date(interviewAt).toISOString(), meeting_url: interviewUrl, notes: interviewNotes } }); setNote(`Interview scheduled with ${a.name}.`); setInterviewFor(null); } catch (err) { setError(err instanceof Error ? err.message : "Could not schedule interview."); } }} className="mt-3 grid gap-2 rounded-lg border border-line bg-surface p-3">
                          <label className="text-xs font-semibold">Interview date and time<input required type="datetime-local" value={interviewAt} onChange={(e) => setInterviewAt(e.target.value)} min={new Date(Date.now() + 600000).toISOString().slice(0,16)} className={field} /></label>
                          <label className="text-xs font-semibold">Meeting link (optional)<input type="url" value={interviewUrl} onChange={(e) => setInterviewUrl(e.target.value)} placeholder="https://" className={field} /></label>
                          <label className="text-xs font-semibold">Notes (optional)<textarea value={interviewNotes} onChange={(e) => setInterviewNotes(e.target.value)} maxLength={2000} rows={2} className={field} /></label>
                          <button className="w-fit rounded-lg bg-accent-grad px-3 py-2 text-xs font-semibold text-white">Confirm interview</button>
                        </form>}
                      </div>
                    ))}
                  </div>
                )}
              </article>
            ))}
            {!mine.length && !posting && <p className="rounded-2xl border border-dashed border-line bg-surface p-8 text-center text-sm text-muted">Jobs you post appear here, with everyone who applies.</p>}
          </div>
        )}
      </main>
    </div>
  );
}
