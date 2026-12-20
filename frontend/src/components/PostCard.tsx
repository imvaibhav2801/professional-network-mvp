"use client";
import { useEffect, useState } from "react";
import Avatar from "@/components/Avatar";
import { Icon } from "@/components/Icon";
import { API, api, getToken } from "@/lib/api";

export type FeedPost = {
  id: number; body: string; topic?: string; created_at?: string;
  author?: { id: number; profile_id?: number; name: string; headline?: string };
  likes?: number; comments?: number; liked?: boolean; my_reaction?: string | null; reactions?: Record<string, number>; saved?: boolean; tags?: string[]; example?: boolean;
};
type Comment = { id: number; body: string; created_at: string; author: { id: number; name: string } };
type MediaItem = { id:number; kind:"image"|"video"; url:string; alt_text?:string };

function ago(iso?: string) {
  if (!iso) return "";
  const s = (Date.now() - new Date(iso.endsWith("Z") || iso.includes("+") ? iso : iso + "Z").getTime()) / 1000;
  if (s < 60) return "now";
  if (s < 3600) return `${Math.floor(s / 60)}m`;
  if (s < 86400) return `${Math.floor(s / 3600)}h`;
  if (s < 604800) return `${Math.floor(s / 86400)}d`;
  return new Date(iso).toLocaleDateString();
}

export default function PostCard({ post, meId, onTag, onDeleted, onNotice }: { post: FeedPost; meId: number | null; onTag: (t: string) => void; onDeleted: (id: number) => void; onNotice: (m: string) => void }) {
  const [p, setP] = useState(post);
  const [open, setOpen] = useState(false);
  const [comments, setComments] = useState<Comment[] | null>(null);
  const [text, setText] = useState("");
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(post.body);
  const [busy, setBusy] = useState(false);
  const [media, setMedia] = useState<MediaItem[]>([]);
  const [reactionMenu, setReactionMenu] = useState(false);
  useEffect(() => { if (!post.example) api<MediaItem[]>(`/posts/${post.id}/media`, {auth:false}).then(setMedia).catch(()=>{}); }, [post.id, post.example]);
  const name = p.author?.name || "Crosslore member";
  const own = meId !== null && p.author?.id === meId && !p.example;

  async function guard(fn: () => Promise<void>) {
    if (p.example) return onNotice("This is an example post. Real posts from members appear here.");
    if (!getToken()) { window.location.href = "/login"; return; }
    try { await fn(); } catch (e) { onNotice(e instanceof Error ? e.message : "Something went wrong."); }
  }
  const reactionOptions = [{id:"like",label:"Like",emoji:"👍"},{id:"celebrate",label:"Celebrate",emoji:"🎉"},{id:"support",label:"Support",emoji:"🤝"},{id:"love",label:"Love",emoji:"❤️"},{id:"insightful",label:"Insightful",emoji:"💡"},{id:"curious",label:"Curious",emoji:"🤔"}];
  const react = (reaction: string) => guard(async () => { const r = await api<{ liked:boolean; likes:number; my_reaction:string|null; reactions:Record<string,number> }>(`/posts/${p.id}/react`, { method: "POST", body: {reaction} }); setP(v=>({...v,liked:r.liked,likes:r.likes,my_reaction:r.my_reaction,reactions:r.reactions})); setReactionMenu(false); });
  const save = () => guard(async () => { const r = await api<{ saved: boolean }>(`/posts/${p.id}/save`, { method: "POST" }); setP((v) => ({ ...v, saved: r.saved })); onNotice(r.saved ? "Saved. Find it under Saved." : "Removed from saved."); });
  async function toggleComments() {
    setOpen((o) => !o);
    if (!open && comments === null && !p.example) {
      try { setComments(await api<Comment[]>(`/posts/${p.id}/comments`, { auth: false })); } catch { setComments([]); }
    }
  }
  const send = () => guard(async () => {
    if (!text.trim()) return;
    setBusy(true);
    try { const c = await api<Comment>(`/posts/${p.id}/comments`, { method: "POST", body: { body: text.trim() } }); setComments((v) => [...(v || []), c]); setP((v) => ({ ...v, comments: (v.comments || 0) + 1 })); setText(""); } finally { setBusy(false); }
  });
  const saveEdit = () => guard(async () => { const r = await api<FeedPost>(`/posts/${p.id}`, { method: "PATCH", body: { body: draft } }); setP((v) => ({ ...v, body: draft, tags: r.tags ?? v.tags })); setEditing(false); });
  const remove = () => guard(async () => { if (!confirm("Delete this post? This can't be undone.")) return; await api(`/posts/${p.id}`, { method: "DELETE" }); onDeleted(p.id); });
  const delComment = (id: number) => guard(async () => { await api(`/posts/comments/${id}`, { method: "DELETE" }); setComments((v) => (v || []).filter((c) => c.id !== id)); setP((v) => ({ ...v, comments: Math.max(0, (v.comments || 1) - 1) })); });
  const reportAuthor = () => guard(async () => { if (!p.author?.id || own) return; const reason = window.prompt("Why are you reporting this post or its author?", "Spam or misleading content"); if (!reason?.trim()) return; await api(`/safety/report/${p.author.id}`, { method: "POST", body: { reason: reason.trim(), details: `Reported from post ${p.id}` } }); onNotice("Report submitted for review. Thank you for helping keep Crosslore safe."); });\n  const share = async () => { const url = `${location.origin}/`; try { await navigator.clipboard.writeText(`${p.body}\n\n${url}`); onNotice("Post text and link copied."); } catch { onNotice("Couldn't copy. Select the text and copy it manually."); } };

  const btn = "inline-flex items-center gap-1.5 rounded-lg px-2 py-1.5 hover:bg-surface-2 hover:text-ink";
  return (
    <article className="mb-3 rounded-2xl border border-line bg-surface p-4 sm:p-5">
      <div className="flex items-center gap-3">
        <Avatar id={p.author?.profile_id} name={name} size={40} />
        <div className="min-w-0">
          {p.author?.profile_id ? <a href={`/profile/${p.author.profile_id}`} className="block truncate text-sm font-semibold hover:underline">{name}</a> : <b className="block text-sm">{name}</b>}
          <span className="block truncate text-xs text-muted">{p.author?.headline || "Crosslore member"}</span>
        </div>
        <span className="ml-auto flex items-center gap-2 text-xs text-muted">{p.example ? <span className="rounded-md bg-surface-2 px-2 py-0.5">Example</span> : ago(p.created_at)}
          {!own && !p.example && <button onClick={reportAuthor} className="rounded-md px-1.5 py-1 text-[11px] font-semibold hover:bg-surface-2 hover:text-ink" aria-label="Report post">Report</button>}{own && !editing && <><button onClick={() => setEditing(true)} aria-label="Edit post" className="hover:text-ink"><Icon name="edit" size={14} /></button><button onClick={remove} aria-label="Delete post" className="hover:text-ink"><Icon name="trash" size={14} /></button></>}</span>
      </div>
      {media.length > 0 && <div className={`my-3 grid gap-2 ${media.length > 1 ? "sm:grid-cols-2" : "grid-cols-1"}`}>{media.map(item => <div key={item.id} className="overflow-hidden rounded-xl border border-line bg-surface-2">{item.kind === "video" ? <video src={`${API}${item.url}`} controls playsInline preload="metadata" className="max-h-[520px] w-full bg-black"/> : <img src={`${API}${item.url}`} alt={item.alt_text || "Post attachment"} loading="lazy" className="max-h-[520px] w-full object-contain"/>}</div>)}</div>}
      {p.topic && <span className="mt-4 inline-flex rounded-md bg-surface-2 px-2.5 py-1 text-xs font-semibold text-accent-ink">{p.topic}</span>}
      {editing ? (
        <div className="my-3"><textarea value={draft} onChange={(e) => setDraft(e.target.value)} aria-label="Edit post text" className="min-h-24 w-full rounded-xl bg-surface-2 p-3 text-sm outline-none" /><div className="mt-2 flex justify-end gap-2"><button onClick={() => { setEditing(false); setDraft(p.body); }} className="rounded-lg border border-line px-3 py-1.5 text-xs">Cancel</button><button onClick={saveEdit} disabled={!draft.trim()} className="rounded-lg bg-accent-grad px-3 py-1.5 text-xs font-semibold text-white disabled:opacity-40">Save changes</button></div></div>
      ) : <p className="my-3 whitespace-pre-wrap text-sm leading-7 text-soft">{p.body}</p>}
      {!!p.tags?.length && <div className="mb-3 flex flex-wrap gap-2">{p.tags.map((t) => <button key={t} onClick={() => onTag(t)} className="text-xs font-semibold text-accent-ink hover:underline">#{t}</button>)}</div>}
      {!p.example && ((p.likes || 0) > 0 || (p.comments || 0) > 0) && <p className="mb-2 text-xs text-muted">{(p.likes || 0) > 0 && `${p.likes} reaction${p.likes === 1 ? "" : "s"}`}{(p.likes || 0) > 0 && (p.comments || 0) > 0 && " · "}{(p.comments || 0) > 0 && `${p.comments} comment${p.comments === 1 ? "" : "s"}`}</p>}
      <div className="flex flex-wrap gap-1 border-t border-line pt-2 text-xs text-muted">
        <div className="relative"><button onClick={() => setReactionMenu(v=>!v)} aria-expanded={reactionMenu} aria-label="Choose a reaction" className={`${btn} ${p.liked ? "font-semibold text-accent-ink" : ""}`}>{reactionOptions.find(x=>x.id===p.my_reaction)?.emoji || "👍"} {reactionOptions.find(x=>x.id===p.my_reaction)?.label || "React"}</button>{reactionMenu && <div className="absolute bottom-full left-0 z-20 mb-2 flex gap-1 rounded-2xl border border-line bg-surface p-2 shadow-xl">{reactionOptions.map(option=><button key={option.id} title={option.label} aria-label={option.label} onClick={()=>react(option.id)} className={`flex flex-col items-center rounded-xl px-2 py-1.5 text-lg transition hover:-translate-y-1 hover:bg-surface-2 ${p.my_reaction===option.id?"bg-surface-2":""}`}><span>{option.emoji}</span><span className="text-[9px] text-muted">{option.label}</span></button>)}</div>}</div>
        <button onClick={toggleComments} aria-expanded={open} className={btn}><Icon name="comment" size={15} /> Comment</button>
        <button onClick={share} className={btn}><Icon name="share" size={15} /> Share</button>
        <button onClick={save} aria-pressed={!!p.saved} className={`${btn} ${p.saved ? "font-semibold text-accent-ink" : ""}`}><Icon name="bookmark" size={15} /> {p.saved ? "Saved" : "Save"}</button>
      </div>
      {open && (
        <div className="mt-3 space-y-3 border-t border-line pt-3">
          {(comments || []).map((c) => (
            <div key={c.id} className="flex gap-2"><Avatar name={c.author.name} size={28} /><div className="min-w-0 flex-1 rounded-xl bg-surface-2 px-3 py-2 text-xs"><b>{c.author.name}</b> <span className="text-muted">{ago(c.created_at)}</span>{meId === c.author.id && <button onClick={() => delComment(c.id)} className="float-right text-muted hover:text-ink" aria-label="Delete comment"><Icon name="trash" size={12} /></button>}<p className="mt-0.5 whitespace-pre-wrap text-soft">{c.body}</p></div></div>))}
          {comments !== null && !comments.length && <p className="text-xs text-muted">No comments yet. Add the first one.</p>}
          {!p.example && <div className="flex gap-2"><input value={text} onChange={(e) => setText(e.target.value)} onKeyDown={(e) => e.key === "Enter" && send()} maxLength={1500} aria-label="Write a comment" placeholder="Add a comment" className="flex-1 rounded-xl bg-surface-2 px-3 py-2 text-sm outline-none" /><button onClick={send} disabled={busy || !text.trim()} className="rounded-xl bg-accent-grad px-4 text-xs font-semibold text-white disabled:opacity-40">Post</button></div>}
        </div>)}
    </article>
  );
}
