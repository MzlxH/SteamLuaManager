import React, { useState, useEffect, useRef, useMemo, useCallback } from "react";
import { createRoot } from "react-dom/client";

const ICONS = {
  search: "M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16Zm10 2-4.35-4.35",
  download: "M12 3v12m0 0 4-4m-4 4-4-4M4 19h16",
  library: "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z",
  list: "M8 6h12M8 12h12M8 18h12M4 6h.01M4 12h.01M4 18h.01",
  cpu: "M9 9h6v6H9zM4 9h2M4 15h2M18 9h2M18 15h2M9 4v2M15 4v2M9 18v2M15 18v2M6 6h12v12H6z",
  hex: "M12 2.8l8 4.6v9.2l-8 4.6-8-4.6V7.4zM12 9.4a2.6 2.6 0 1 0 0 5.2 2.6 2.6 0 0 0 0-5.2Z",
  wand: "M3 21 15 9M14 4l1.2 2.8L18 8l-2.8 1.2L14 12l-1.2-2.8L10 8l2.8-1.2zM19 14l.8 1.7 1.7.8-1.7.8L19 19l-.8-1.7-1.7-.8 1.7-.8z",
  settings: "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6ZM19.4 15a1.7 1.7 0 0 0 .34 1.87l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.7 1.7 0 0 0-1.87-.34 1.7 1.7 0 0 0-1 1.55V21a2 2 0 1 1-4 0v-.09a1.7 1.7 0 0 0-1.11-1.55 1.7 1.7 0 0 0-1.87.34l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.7 1.7 0 0 0 .34-1.87 1.7 1.7 0 0 0-1.55-1H3a2 2 0 1 1 0-4h.09a1.7 1.7 0 0 0 1.55-1.11 1.7 1.7 0 0 0-.34-1.87l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.7 1.7 0 0 0 1.87.34h.01a1.7 1.7 0 0 0 1-1.55V3a2 2 0 1 1 4 0v.09a1.7 1.7 0 0 0 1 1.55 1.7 1.7 0 0 0 1.87-.34l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.7 1.7 0 0 0-.34 1.87v.01a1.7 1.7 0 0 0 1.55 1H21a2 2 0 1 1 0 4h-.09a1.7 1.7 0 0 0-1.55 1Z",
  file: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M8 13h8M8 17h8M8 9h2",
  check: "M20 6 9 17l-5-5",
  x: "M18 6 6 18M6 6l12 12",
  alert: "M12 9v4m0 4h.01M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z",
  refresh: "M21 12a9 9 0 1 1-2.64-6.36M21 3v6h-6",
  trash: "M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6M10 11v6M14 11v6",
  pin: "M12 17v5M9 3h6l-1 7 3 3H7l3-3-1-7Z",
  play: "m6 4 14 8-14 8V4Z",
  pause: "M8 5v14M16 5v14",
  chevron: "m9 6 6 6-6 6",
  plus: "M12 5v14M5 12h14",
  sun: "M12 17a5 5 0 1 0 0-10 5 5 0 0 0 0 10ZM12 1v2M12 21v2M4.2 4.2l1.4 1.4M18.4 18.4l1.4 1.4M1 12h2M21 12h2M4.2 19.8l1.4-1.4M18.4 5.6l1.4-1.4",
  moon: "M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z",
  folder: "M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7Z",
  shield: "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z",
  cloud: "M17.5 19a4.5 4.5 0 0 0 .5-8.97A6 6 0 0 0 6.3 9.5 4.5 4.5 0 0 0 7 19h10.5Z",
  arrow: "M5 12h14m-6-6 6 6-6 6",
  copy: "M9 9h10v10H9zM5 15V5h10",
  info: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20ZM12 16v-4M12 8h.01",
  zap: "M13 2 3 14h8l-1 8 10-12h-8l1-8Z",
  lock: "M5 11h14v10H5zM8 11V7a4 4 0 0 1 8 0v4",
  globe: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20ZM2 12h20M12 2a15 15 0 0 1 0 20 15 15 0 0 1 0-20Z",
  clock: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20ZM12 6v6l4 2",
  back: "M19 12H5m6 6-6-6 6-6",
  grid: "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z",
  home: "M3 11 12 3l9 8M5 10v10h14V10",
};

function Icon({ name, size = 18, className = "" }) {
  const d = ICONS[name] || ICONS.info;
  return (
    <svg className={"icon " + className} width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={d} />
    </svg>
  );
}

async function apiGet(path) {
  const r = await fetch(path, { cache: "no-store" });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.error || "HTTP " + r.status);
  return d;
}

async function apiPost(path, body) {
  const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.error || "HTTP " + r.status);
  return d;
}

function Toggle({ checked, onChange, label, disabled }) {
  return (
    <button type="button" role="switch" aria-checked={checked} aria-label={label} disabled={disabled}
      className={"toggle" + (checked ? " on" : "")} onClick={() => onChange(!checked)}>
      <span className="toggle-knob" />
    </button>
  );
}

function Spinner({ size = 16 }) {
  return <span className="spinner" style={{ width: size, height: size }} aria-hidden="true" />;
}

function Art({ appid, kind, className = "", alt = "" }) {
  const [failed, setFailed] = useState(false);
  useEffect(() => { setFailed(false); }, [appid, kind]);
  if (failed) return null;
  return <img className={className} src={`/api/art/${appid}/${kind}`} alt={alt} loading="lazy" draggable="false" onError={() => setFailed(true)} />;
}

function LogoArt({ appid, alt = "", className = "", onFail }) {
  const [src, setSrc] = useState(null);
  useEffect(() => {
    let alive = true;
    setSrc(null);
    const img = new Image();
    img.onload = () => {
      if (!alive) return;
      try {
        const c = document.createElement("canvas");
        c.width = img.naturalWidth; c.height = img.naturalHeight;
        const ctx = c.getContext("2d");
        ctx.drawImage(img, 0, 0);
        const data = ctx.getImageData(0, 0, c.width, c.height).data;
        let minX = c.width, minY = c.height, maxX = -1, maxY = -1;
        for (let y = 0; y < c.height; y++) {
          for (let x = 0; x < c.width; x++) {
            if (data[(y * c.width + x) * 4 + 3] > 8) {
              if (x < minX) minX = x;
              if (x > maxX) maxX = x;
              if (y < minY) minY = y;
              if (y > maxY) maxY = y;
            }
          }
        }
        if (maxX < minX || maxY < minY) { onFail && onFail(); return; }
        const pad = 2;
        minX = Math.max(0, minX - pad); minY = Math.max(0, minY - pad);
        maxX = Math.min(c.width - 1, maxX + pad); maxY = Math.min(c.height - 1, maxY + pad);
        const out = document.createElement("canvas");
        out.width = maxX - minX + 1; out.height = maxY - minY + 1;
        out.getContext("2d").drawImage(c, minX, minY, out.width, out.height, 0, 0, out.width, out.height);
        setSrc(out.toDataURL("image/png"));
      } catch (e) { onFail && onFail(); }
    };
    img.onerror = () => { if (alive) onFail && onFail(); };
    img.src = "/api/art/" + appid + "/logo";
    return () => { alive = false; };
  }, [appid]);
  if (!src) return null;
  return <img className={className} src={src} alt={alt} />;
}

function StatusPill({ installed }) {
  if (!installed) return <span className="pill neutral">未入库</span>;
  if (installed.enabled) return <span className="pill ok"><span className="dot ok" />已启用</span>;
  return <span className="pill warn"><span className="dot warn" />已禁用</span>;
}

function LuaBlock({ code, onCopied }) {
  const ref = useRef(null);
  async function copy() {
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(code);
        onCopied && onCopied("已复制到剪贴板");
        return;
      }
    } catch (e) { /* opaque origin */ }
    try {
      const range = document.createRange();
      range.selectNodeContents(ref.current);
      const sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
      onCopied && onCopied("已选中代码，按 Ctrl+C 复制");
    } catch (e) {
      onCopied && onCopied("请手动选择代码复制");
    }
  }
  return (
    <div className="lua-wrap">
      <pre className="lua" ref={ref} tabIndex={0}>{code}</pre>
      <button type="button" className="lua-copy" onClick={copy}><Icon name="copy" size={13} /> 复制</button>
    </div>
  );
}

function ToastStack({ toasts }) {
  return (
    <div className="toasts" aria-live="polite">
      {toasts.map((t) => (
        <div key={t.id} className={"toast " + t.kind}>
          <Icon name={t.kind === "warn" || t.kind === "err" ? "alert" : "check"} size={15} />
          <span>{t.text}</span>
        </div>
      ))}
    </div>
  );
}

function Modal({ title, onClose, children, width = 440 }) {
  useEffect(() => {
    const onKey = (e) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  return (
    <div className="overlay" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <div className="modal" role="dialog" aria-modal="true" aria-label={title} style={{ width }}>
        <div className="modal-head">
          <h2>{title}</h2>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="关闭"><Icon name="x" size={18} /></button>
        </div>
        <div className="modal-body">{children}</div>
      </div>
    </div>
  );
}

function ImportModal({ job, onClose, onOpenKernel }) {
  const steps = job.steps || [];
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    if (!job.busy) return undefined;
    const t = setInterval(() => setNow(Date.now()), 500);
    return () => clearInterval(t);
  }, [job.busy]);
  const elapsed = job.started ? Math.max(0, Math.round((now - job.started) / 1000)) : 0;
  const ico = (st) => (st === "ok" ? "check" : st === "warn" || st === "err" ? "alert" : "info");
  return (
    <Modal title={job.busy ? "正在入库到 Steam…" : job.ok ? "已入库到 Steam" : "入库完成（有提示）"} onClose={onClose} width={460}>
      <div className="import-head">
        <Art appid={job.appid} kind="poster" className="import-poster" />
        <div>
          <div className="import-name">{job.name || `App ${job.appid}`}</div>
          <div className="import-sub mono">AppID {job.appid}{job.busy ? ` · 已用 ${elapsed}s` : ""}</div>
        </div>
      </div>
      {steps.length > 0 && (
        <div className="import-steps">
          {steps.map((st) => (
            <div className={"import-step " + st.status} key={st.key}>
              <span className="import-step-ico">{st.status === "running" ? <Spinner size={12} /> : <Icon name={ico(st.status)} size={14} />}</span>
              <div className="import-step-body">
                <div className="import-step-label">{st.label}</div>
                <div className="import-step-detail">{st.detail}</div>
              </div>
            </div>
          ))}
        </div>
      )}
      {job.busy && steps.length === 0 && <div className="vl-loading"><Spinner size={16} /> 正在写入 Lua、下载 manifest 并检查内核…</div>}
      {job.error && <div className="vl-banner err" role="alert"><Icon name="alert" size={15} /><div><strong>入库失败</strong><span>{job.error}</span></div></div>}
      <div className="confirm-actions">
        {!job.busy && !job.ok && <button type="button" className="ghost-btn" onClick={onOpenKernel}>打开内核面板</button>}
        {job.busy ? <button type="button" className="ghost-btn" onClick={onClose}>后台继续</button> : <button type="button" className="primary-btn" onClick={onClose}>完成</button>}
      </div>
    </Modal>
  );
}

/* ---------------- Game drawer ---------------- */

function GameDrawer({ appid, initial, onClose, onChanged, toast, onImport }) {
  const [game, setGame] = useState(initial || null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [includeDlc, setIncludeDlc] = useState(true);
  const [pin, setPin] = useState(false);
  const [nameComment, setNameComment] = useState(true);
  const [preview, setPreview] = useState(null);
  const [previewing, setPreviewing] = useState(false);
  const [busy, setBusy] = useState("");
  const [result, setResult] = useState(null);
  const [genError, setGenError] = useState("");
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [manifestInfo, setManifestInfo] = useState(null);
  const detail = game && Array.isArray(game.depots) ? game : null;

  useEffect(() => {
    let alive = true;
    setLoading(true); setError(""); setGame(initial || null); setResult(null); setGenError(""); setManifestInfo(null);
    apiGet(`/api/game/${appid}`).then((g) => {
      if (!alive) return;
      setGame(g);
      setPin(!!(g.installed && g.installed.pinned));
      setIncludeDlc(true);
      setNameComment(true);
    }).catch((e) => { if (alive) setError(e.message || "加载失败"); })
      .finally(() => { if (alive) setLoading(false); });
    return () => { alive = false; };
  }, [appid]);

  useEffect(() => {
    if (!detail) return;
    let alive = true;
    setPreviewing(true);
    const t = setTimeout(() => {
      apiPost("/api/lua/preview", { appid, includeDlc, pin, nameComment }).then((r) => {
        if (alive) setPreview(r);
      }).catch((e) => { if (alive) setPreview({ lua: "-- 预览失败：" + e.message, stats: null }); })
        .finally(() => { if (alive) setPreviewing(false); });
    }, 180);
    return () => { alive = false; clearTimeout(t); };
  }, [detail, appid, includeDlc, pin, nameComment]);

  async function runGenerate() {
    if (busy) return;
    setBusy("gen"); setGenError("");
    try {
      const r = await apiPost("/api/lua/generate", { appid, includeDlc, pin, nameComment });
      setResult(r.result);
      toast(`已写入 config/lua/${appid}.lua`, "ok");
      onChanged(r.state, r.library);
      const g = await apiGet(`/api/game/${appid}`);
      setGame(g);
    } catch (e) {
      setGenError(e.message || "生成失败");
    } finally {
      setBusy("");
    }
  }

  async function toggleEnabled(enabled) {
    setBusy("toggle");
    try {
      const r = await apiPost("/api/lua/toggle", { appid, enabled });
      toast(enabled ? "已启用 " + (game?.name || appid) : "已禁用 " + (game?.name || appid), enabled ? "ok" : "warn");
      onChanged(r.state, r.library);
      setGame((g) => g ? { ...g, installed: { ...(g.installed || {}), enabled } } : g);
    } catch (e) { toast(e.message || "操作失败", "err"); }
    finally { setBusy(""); }
  }

  async function togglePin(pinned) {
    setBusy("pin");
    try {
      const r = await apiPost("/api/lua/pin", { appid, pinned });
      toast(pinned ? "已固定 manifest 版本" : "已取消固定", "ok");
      onChanged(r.state, r.library);
      setGame((g) => g ? { ...g, installed: { ...(g.installed || {}), pinned } } : g);
      setPin(pinned);
    } catch (e) { toast(e.message || "操作失败", "err"); }
    finally { setBusy(""); }
  }

  async function doDelete() {
    setConfirmDelete(false);
    setBusy("delete");
    try {
      const r = await apiPost("/api/lua/delete", { appid });
      toast("已删除 " + (game?.name || appid) + " 的 Lua 清单", "warn");
      onChanged(r.state, r.library);
      onClose();
    } catch (e) { toast(e.message || "删除失败", "err"); }
    finally { setBusy(""); }
  }

  async function downloadManifests() {
    setBusy("manifest"); setManifestInfo(null);
    try {
      const r = await apiPost("/api/manifest/download", { appid });
      setManifestInfo(r.result);
      toast(`manifest 下载完成 ${r.result.ok}/${r.result.total}`, r.result.ok ? "ok" : "warn");
      onChanged(r.state, null);
    } catch (e) { toast(e.message || "下载失败", "err"); }
    finally { setBusy(""); }
  }

  const inst = detail?.installed;
  const lua = preview?.lua || detail?.lua || "";
  const stats = preview?.stats;

  return (
    <div className="vl-overlay" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <aside className="vl-drawer" role="dialog" aria-modal="true" aria-label={game?.name || "游戏详情"}>
        <div className="vl-drawer-head">
          <Art appid={appid} kind="hero" className="vl-drawer-bg" />
          <div className="vl-drawer-head-shade" />
          <Art appid={appid} kind="poster" className="vl-drawer-poster" />
          <div className="vl-drawer-title">
            <div className="vl-drawer-name">{game?.name || initial?.name || (loading ? "加载中…" : `App ${appid}`)}</div>
            <div className="vl-drawer-en">{game?.en || initial?.en || ""}</div>
            <div className="vl-drawer-meta">
              <span className="mono">AppID {appid}</span>
              {detail ? <span>{detail.depots.length} depots</span> : initial && initial.depots != null ? <span>{initial.depots} depots</span> : null}
              {detail ? <span>{detail.dlc.length} DLC</span> : initial && initial.dlc != null ? <span>{initial.dlc} DLC</span> : null}
              {detail && <StatusPill installed={inst} />}
            </div>
          </div>
          <button type="button" className="vl-icon-btn" onClick={onClose} aria-label="关闭"><Icon name="x" size={18} /></button>
        </div>

        <div className="vl-drawer-body">
          {loading && <div className="vl-loading"><Spinner size={16} /> 正在读取游戏信息…</div>}
          {error && <div className="vl-banner err" role="alert"><Icon name="alert" size={15} /><div><strong>加载失败</strong><span>{error}</span></div></div>}
          {detail && (
            <>
              {detail.short && <div className="card-desc" style={{ marginBottom: 0 }}>{detail.short}</div>}
              {inst && (
                <div className="vl-drawer-actions">
                  <div className="vl-drawer-action">
                    <div><div className="vl-drawer-action-title">启用入库</div><div className="vl-drawer-action-sub">{inst.enabled ? "Lua 位于 config/lua" : "已移至 config/lua/Disable"}</div></div>
                    <Toggle checked={inst.enabled} onChange={toggleEnabled} label="启用入库" disabled={busy === "toggle"} />
                  </div>
                  <div className="vl-drawer-action">
                    <div><div className="vl-drawer-action-title">固定 manifest 版本</div><div className="vl-drawer-action-sub">{inst.pinned ? "已写入 setManifestid" : "跟随最新版本"}</div></div>
                    <Toggle checked={!!inst.pinned} onChange={togglePin} label="固定 manifest 版本" disabled={busy === "pin"} />
                  </div>
                </div>
              )}

              <div className="hint" style={{ marginTop: 0 }}>
                <Icon name="info" size={13} /> 点底部「入库到 Steam」会依次写入 Lua、下载 manifest、检查内核，完成后重启 Steam 生效。
              </div>
              <div className="vl-drawer-label">生成选项</div>
              <div className="vl-drawer-actions">
                <div className="vl-drawer-action">
                  <div><div className="vl-drawer-action-title">包含 DLC</div><div className="vl-drawer-action-sub">{detail.dlc.length} 个 DLC 一并写入</div></div>
                  <Toggle checked={includeDlc} onChange={setIncludeDlc} label="包含 DLC" disabled={detail.dlc.length === 0} />
                </div>
                <div className="vl-drawer-action">
                  <div><div className="vl-drawer-action-title">固定 manifest 版本</div><div className="vl-drawer-action-sub">为每个 depot 追加 setManifestid(depot, "gid", 0)</div></div>
                  <Toggle checked={pin} onChange={setPin} label="固定 manifest 版本" />
                </div>
                <div className="vl-drawer-action">
                  <div><div className="vl-drawer-action-title">写入名称注释</div><div className="vl-drawer-action-sub">行尾追加 -- 游戏名</div></div>
                  <Toggle checked={nameComment} onChange={setNameComment} label="写入名称注释" />
                </div>
              </div>

              {detail.depots.length > 0 && (
                <>
                  <div className="vl-drawer-label">Depots <span>{detail.depots.length} 个</span></div>
                  <div className="depot-list">
                    {detail.depots.slice(0, 8).map((d, i) => (
                      <div className="depot-row" key={d.id}>
                        <span className="depot-idx">{i + 1}</span>
                        <span className="mono depot-id">{d.id}</span>
                        <span className="mono depot-gid" title={d.gid}>{d.gid ? d.gid.slice(0, 10) + "…" : "—"}</span>
                        <span className="depot-size">{d.dlc ? "DLC" : ""}</span>
                      </div>
                    ))}
                  </div>
                </>
              )}

              {detail.dlc.length > 0 && (
                <>
                  <div className="vl-drawer-label">DLC <span>{detail.dlc.length} 个</span></div>
                  <div className="chip-row">
                    {detail.dlcNames.map((n, i) => <span className="chip" key={i}>{n}</span>)}
                    {detail.dlc.length > detail.dlcNames.length && <span className="chip muted">+{detail.dlc.length - detail.dlcNames.length} 个</span>}
                  </div>
                </>
              )}

              <div className="vl-drawer-label">Lua 预览 <span className="mono">config/lua/{appid}.lua</span></div>
              {previewing && !preview ? <div className="vl-loading"><Spinner size={14} /> 生成预览…</div> : <LuaBlock code={lua} onCopied={(m) => toast(m)} />}
              {stats && (
                <div className="hint" style={{ marginTop: 0 }}>
                  <Icon name="info" size={13} /> {stats.depots} 个 depot · 命中 {stats.matched} 个密钥 · {stats.dlc} 个 DLC · {stats.lines} 行
                </div>
              )}

              {genError && (
                <div className="vl-banner err" role="alert">
                  <Icon name="alert" size={15} />
                  <div><strong>生成失败</strong><span>{genError}</span></div>
                  <button type="button" className="vl-btn glass small" onClick={runGenerate}>重试</button>
                </div>
              )}
              {result && (
                <div className="vl-banner ok" role="status">
                  <Icon name="check" size={15} />
                  <div><strong>已写入 Lua 清单</strong><span className="mono">{result.path}</span></div>
                </div>
              )}
              {manifestInfo && (
                <div className={"vl-banner " + (manifestInfo.ok ? "ok" : "warn")} role="status">
                  <Icon name={manifestInfo.ok ? "check" : "alert"} size={15} />
                  <div><strong>manifest 下载 {manifestInfo.ok}/{manifestInfo.total}</strong><span>{manifestInfo.results.map((r) => r.depot + (r.ok ? " ✓" : " ✗")).join(" · ")}</span></div>
                </div>
              )}
            </>
          )}
        </div>

        <div className="vl-drawer-foot">
          {inst && <button type="button" className="vl-btn glass danger" onClick={() => setConfirmDelete(true)} aria-label="删除 Lua" disabled={busy === "delete"}><Icon name="trash" size={15} /></button>}
          {detail && detail.depots.length > 0 && (
            <button type="button" className="vl-btn glass" onClick={downloadManifests} disabled={busy === "manifest"} title="下载该游戏所有 depot 的 manifest 到 depotcache">
              {busy === "manifest" ? <Spinner size={14} /> : <Icon name="download" size={15} />} 清单
            </button>
          )}
          <button type="button" className="vl-btn glass" onClick={runGenerate} disabled={busy === "gen" || loading || !detail} title="只写入 Lua，不下载 manifest">
            {busy === "gen" ? <Spinner size={14} /> : null} 仅 Lua
          </button>
          <button type="button" className="vl-cta grow" onClick={() => onImport(appid, { includeDlc, pin, nameComment })} disabled={loading || !detail}>
            <Icon name="zap" size={15} /> 入库到 Steam
          </button>
        </div>
      </aside>
      {confirmDelete && (
        <Modal title="删除 Lua 清单" onClose={() => setConfirmDelete(false)}>
          <p className="confirm-body">将删除 {game?.name || appid} 的 config/lua/{appid}.lua（含 Disable 目录下的副本），Steam 下次启动后不再加载该游戏。</p>
          <div className="confirm-actions">
            <button type="button" className="ghost-btn" onClick={() => setConfirmDelete(false)}>取消</button>
            <button type="button" className="primary-btn danger" onClick={doDelete}>删除</button>
          </div>
        </Modal>
      )}
    </div>
  );
}

/* ---------------- Panels ---------------- */

function PanelImported({ library, onOpen, onChanged, toast }) {
  const [filter, setFilter] = useState("all");
  const installed = library.installed || [];
  const list = installed.filter((g) => filter === "all" || (filter === "enabled" ? g.installed.enabled : !g.installed.enabled));
  const counts = { all: installed.length, enabled: installed.filter((g) => g.installed.enabled).length, disabled: installed.filter((g) => !g.installed.enabled).length };

  async function toggle(g, enabled) {
    try {
      const r = await apiPost("/api/lua/toggle", { appid: g.appid, enabled });
      toast((enabled ? "已启用 " : "已禁用 ") + g.name, enabled ? "ok" : "warn");
      onChanged(r.state, r.library);
    } catch (e) { toast(e.message || "操作失败", "err"); }
  }
  async function pin(g) {
    try {
      const r = await apiPost("/api/lua/pin", { appid: g.appid, pinned: !g.installed.pinned });
      toast((g.installed.pinned ? "已取消固定 " : "已固定 ") + g.name, "ok");
      onChanged(r.state, r.library);
    } catch (e) { toast(e.message || "操作失败", "err"); }
  }
  async function del(g) {
    try {
      const r = await apiPost("/api/lua/delete", { appid: g.appid });
      toast("已删除 " + g.name, "warn");
      onChanged(r.state, r.library);
    } catch (e) { toast(e.message || "删除失败", "err"); }
  }

  return (
    <div className="imported-page">
      <div className="filter-tabs" role="tablist" aria-label="筛选已入库游戏">
        {[["all", "全部"], ["enabled", "已启用"], ["disabled", "已禁用"]].map(([id, label]) => (
          <button type="button" role="tab" aria-selected={filter === id} key={id} className={"filter-tab" + (filter === id ? " on" : "")} onClick={() => setFilter(id)}>
            {label} <span className="filter-count">{counts[id]}</span>
          </button>
        ))}
      </div>
      {list.length === 0 ? (
        <div className="empty">
          <div className="empty-icon"><Icon name="library" size={24} /></div>
          <div className="empty-title">{filter === "disabled" ? "没有已禁用的游戏" : "还没有入库的游戏"}</div>
          <div className="empty-sub">在首页搜索游戏并生成第一个 Lua 清单。</div>
        </div>
      ) : (
        <div className="imported-grid">
          {list.map((g) => (
            <div key={g.appid} className={"imported-card" + (g.installed.enabled ? "" : " off")}>
              <button type="button" className="imported-main" onClick={() => onOpen(g.appid)}>
                <Art appid={g.appid} kind="poster" className="imported-poster" />
                <div className="imported-info">
                  <div className="imported-name" title={g.name}>{g.name}</div>
                  <div className="imported-sub"><span className="mono">{g.appid}</span> · {g.depots} depots · {g.dlc} DLC</div>
                  <div className="imported-sub">更新于 {g.installed.updated}</div>
                </div>
              </button>
              <div className="imported-foot">
                <StatusPill installed={g.installed} />
                <div className="row-actions">
                  <button type="button" className={"pin-btn" + (g.installed.pinned ? " on" : "")} onClick={() => pin(g)} aria-label="固定 manifest 版本"><Icon name="pin" size={13} /> {g.installed.pinned ? "已固定" : "未固定"}</button>
                  <Toggle checked={g.installed.enabled} onChange={(v) => toggle(g, v)} label={"启用 " + g.name} />
                  <button type="button" className="icon-btn tiny danger-text" onClick={() => del(g)} aria-label={"删除 " + g.name}><Icon name="trash" size={14} /></button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function PanelManifest({ state, onChanged, toast }) {
  const [key, setKey] = useState("");
  const [upstreams, setUpstreams] = useState(null);
  const [testing, setTesting] = useState(false);
  const [saving, setSaving] = useState(false);

  async function saveKey() {
    setSaving(true);
    try {
      const r = await apiPost("/api/manifest/hubkey", { key });
      toast(key.trim() ? "ManifestHub API Key 已保存（DPAPI 加密）" : "已清除 ManifestHub API Key", "ok");
      onChanged(r.state, null);
      setKey("");
    } catch (e) { toast(e.message || "保存失败", "err"); }
    finally { setSaving(false); }
  }
  async function test() {
    setTesting(true);
    try {
      const r = await apiPost("/api/manifest/test", {});
      setUpstreams(r.upstreams);
      const ok = r.upstreams.filter((u) => u.status === "ok").length;
      toast(`上游测试完成：${ok}/${r.upstreams.length} 可用`, ok ? "ok" : "warn");
    } catch (e) { toast(e.message || "测试失败", "err"); }
    finally { setTesting(false); }
  }
  async function toggleMonitor(enabled) {
    try {
      const r = await apiPost("/api/manifest/monitor", { enabled });
      toast(enabled ? "清单监听已开启" : "清单监听已关闭", "ok");
      onChanged(r.state, null);
    } catch (e) { toast(e.message || "操作失败", "err"); }
  }

  return (
    <div className="stack">
      <div className="card">
        <div className="card-head">
          <div className="card-title"><span className="card-ico"><Icon name="lock" size={16} /></span>ManifestHub API Key</div>
          <span className={"pill " + (state.manifest.hubSaved ? "ok" : "neutral")}>{state.manifest.hubSaved ? "已保存" : "未填写"}</span>
        </div>
        <p className="card-desc">用于从 ManifestHub 直接下载 manifest。Key 24 小时有效，使用 Windows DPAPI 加密保存在 settings.json。</p>
        <div className="field-row">
          <input className="input mono" type="text" aria-label="ManifestHub API Key" placeholder="粘贴 API Key…" value={key} onChange={(e) => setKey(e.target.value)} />
          <button type="button" className="primary-btn" onClick={saveKey} disabled={saving}>{saving ? <Spinner size={14} /> : "保存 Key"}</button>
        </div>
        {state.manifest.hubSaved && <div className="hint ok"><Icon name="check" size={14} /> 已保存（DPAPI 加密）</div>}
      </div>

      <div className="card">
        <div className="card-head">
          <div className="card-title"><span className="card-ico"><Icon name="globe" size={16} /></span>取码上游</div>
          <button type="button" className="ghost-btn small" onClick={test} disabled={testing}>{testing ? <><Spinner size={13} /> 测试中…</> : <><Icon name="refresh" size={13} /> 测试上游</>}</button>
        </div>
        <p className="card-desc">依次向 5 个上游取 manifest_request_code，再从 Steam 官方 CDN 下载 manifest。失败的上游会冷却 60 秒。</p>
        <div className="upstream-list">
          {(upstreams || []).map((u) => (
            <div className="upstream-row" key={u.id}>
              <span className={"dot " + (u.status === "ok" ? "ok" : "err")} />
              <span className="upstream-name">{u.name}</span>
              <span className="mono upstream-url">{u.url}</span>
              <span className="upstream-lat">{u.status === "ok" ? u.latency + " ms" : "不可用"}</span>
            </div>
          ))}
          {!upstreams && <div className="hint" style={{ marginTop: 0 }}><Icon name="info" size={13} /> 点击「测试上游」查看各上游可用性与延迟。</div>}
        </div>
      </div>

      <div className="card card-wide">
        <div className="card-head">
          <div className="card-title"><span className="card-ico"><Icon name="clock" size={16} /></span>清单监听</div>
          <Toggle checked={!!state.manifest.monitor.enabled} onChange={toggleMonitor} label="清单监听" />
        </div>
        <p className="card-desc">监听 Steam 的 logs/content_log.txt，发现 Steam 请求 manifest 时自动补齐到 depotcache。</p>
        {state.manifest.monitor.enabled && (
          <div className="hint"><Icon name="info" size={13} /> 运行中：{state.manifest.monitor.running ? "是" : "否"} · 已补齐 {state.manifest.monitor.fetched} 个{state.manifest.monitor.last ? " · 最近 " + state.manifest.monitor.last : ""}</div>
        )}
      </div>
    </div>
  );
}

function PanelKernel({ state, onChanged, toast }) {
  const k = state.kernel;
  const [busy, setBusy] = useState("");
  const [toml, setToml] = useState(null);

  async function run(key, fn, okMsg) {
    if (busy) return;
    setBusy(key);
    try {
      const r = await fn();
      if (r.state) onChanged(r.state, null);
      toast(typeof okMsg === "function" ? okMsg(r) : okMsg, "ok");
      return r;
    } catch (e) { toast(e.message || "操作失败", "err"); }
    finally { setBusy(""); }
  }

  const hasUpdate = k.latest && k.version && k.latest !== k.version;

  return (
    <div className="stack">
      <div className="card card-wide">
        <div className="card-head">
          <div className="card-title"><span className="card-ico"><Icon name="hex" size={16} /></span>OpenSteamTool 内核</div>
          <span className={"pill " + (!k.installed ? "neutral" : k.enabled ? "ok" : "warn")}>
            <span className={"dot " + (!k.installed ? "idle" : k.enabled ? "ok" : "warn")} />
            {!k.installed ? "未安装" : k.enabled ? "运行中" : "已禁用"}
          </span>
        </div>
        <p className="card-desc">内核由 OpenSteamTool 提供（GPL-3.0），负责在 Steam 进程内加载 config/lua 下的清单。管理端只负责下载、释放与启停。</p>
        <div className="kv-grid">
          <div className="kv"><div className="kv-k">当前版本</div><div className="kv-v mono">{k.version || "—"}</div></div>
          <div className="kv"><div className="kv-k">最新版本</div><div className="kv-v mono">{k.latest || "—"}</div></div>
          <div className="kv"><div className="kv-k">内核文件</div><div className="kv-v mono small">{k.files && k.files.length ? k.files.join(" · ") : "—"}</div></div>
        </div>
        <div className="btn-row">
          <button type="button" className="ghost-btn" onClick={() => run("check", () => apiPost("/api/kernel/check", {}), (r) => "最新版本 " + r.remote.version)} disabled={!!busy}>{busy === "check" ? <><Spinner size={13} /> 检查中…</> : <><Icon name="refresh" size={14} /> 检查更新</>}</button>
          {k.installed ? (
            <>
              <button type="button" className={k.installed && !k.enabled && !k.hasEntry ? "primary-btn" : "ghost-btn"} onClick={() => run("toggle", () => apiPost("/api/kernel/toggle", { enabled: !k.enabled }), k.enabled ? "内核已禁用" : (k.hasEntry ? "内核已启用" : "内核已更新并启用"))} disabled={!!busy}>{busy === "toggle" ? <Spinner size={13} /> : <Icon name={k.enabled ? "pause" : "play"} size={14} />} {k.enabled ? "禁用内核" : (k.hasEntry ? "启用内核" : "更新并启用")}</button>
              {hasUpdate && <button type="button" className="primary-btn" onClick={() => run("install", () => apiPost("/api/kernel/install", { downloadUrl: k.downloadUrl }), (r) => "内核已更新到 " + (r.result.version || k.latest))} disabled={!!busy}>{busy === "install" ? <><Spinner size={13} /> 下载安装中…</> : <><Icon name="download" size={14} /> 更新到 {k.latest}</>}</button>}
              <button type="button" className="ghost-btn danger-text" onClick={() => run("uninstall", () => apiPost("/api/kernel/uninstall", {}), "内核已卸载")} disabled={!!busy}>{busy === "uninstall" ? <Spinner size={13} /> : <Icon name="trash" size={14} />} 卸载内核</button>
            </>
          ) : (
            <button type="button" className="primary-btn" onClick={() => run("install", () => apiPost("/api/kernel/install", { downloadUrl: k.downloadUrl }), (r) => "内核已安装 " + (r.result.version || ""))} disabled={!!busy}>{busy === "install" ? <><Spinner size={13} /> 下载安装中…</> : <><Icon name="download" size={14} /> 安装 {k.latest || "内核"}</>}</button>
          )}
        </div>
        {k.installed && !k.hasEntry && <div className="hint warn"><Icon name="alert" size={13} /> 当前是旧版内核，缺少 dwmapi.dll 注入入口，点「更新并启用」会自动升级到最新版。</div>}
        {k.notes && <div className="hint"><Icon name="info" size={13} /> 更新内容：{k.notes.split("\n").slice(0, 3).join(" ").replace(/^-\s*/gm, "").slice(0, 160)}</div>}
      </div>

      <div className="card">
        <div className="card-head">
          <div className="card-title"><span className="card-ico"><Icon name="file" size={16} /></span>opensteamtool.toml</div>
          <span className={"pill " + (k.tomlReady ? "ok" : "neutral")}>{k.tomlReady ? "已就绪" : "未找到"}</span>
        </div>
        <p className="card-desc">按本机 steamclient64.dll / steamui.dll 的 SHA256 拉取签名配置，决定 manifest 上游与 Lua 目录。</p>
        <div className="btn-row">
          <button type="button" className="ghost-btn" onClick={async () => { const r = await run("toml", () => apiPost("/api/kernel/toml", {}), (r) => `签名配置 ${r.result.ok}/${r.result.total} 已拉取`); if (r) setToml(r.result); }} disabled={!!busy}>{busy === "toml" ? <><Spinner size={13} /> 拉取中…</> : <><Icon name="download" size={14} /> 拉取签名配置</>}</button>
        </div>
        {toml && toml.results && (
          <div className="hint" style={{ display: "block" }}>
            {toml.results.map((r) => <div key={r.channel + r.component} className={r.ok ? "hint ok" : "hint warn"} style={{ marginTop: 4 }}><Icon name={r.ok ? "check" : "alert"} size={13} /> {r.channel}/{r.component} · {r.ok ? "已保存" : r.error}</div>)}
          </div>
        )}
      </div>

      <div className="card">
        <div className="card-head">
          <div className="card-title"><span className="card-ico"><Icon name="shield" size={16} /></span>禁止 Steam 自动更新</div>
          <Toggle checked={!!k.steamCfg} onChange={(v) => run("cfg", () => apiPost("/api/kernel/steamcfg", { enabled: v }), v ? "已写入 steam.cfg" : "已移除 steam.cfg")} label="禁止 Steam 自动更新" />
        </div>
        <p className="card-desc">写入只读的 steam.cfg（BootStrapperInhibitAll=Enable），避免 Steam 更新后内核失效。</p>
      </div>
    </div>
  );
}

function PanelTrainers({ toast }) {
  const [input, setInput] = useState("");
  const [tick, setTick] = useState(0);
  const [results, setResults] = useState(null);
  const [searching, setSearching] = useState(false);
  const [translated, setTranslated] = useState([]);
  const [featured, setFeatured] = useState([]);
  const [featuredTotal, setFeaturedTotal] = useState(0);
  const [detail, setDetail] = useState(null);
  const [detailFor, setDetailFor] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [busy, setBusy] = useState("");
  const [downloaded, setDownloaded] = useState(null);
  const q = input.trim();

  const loadFeatured = useCallback(async () => {
    try {
      const r = await apiGet("/api/trainers/featured?count=24");
      setFeatured(r.results || []);
      setFeaturedTotal(r.total || 0);
    } catch (e) {
      setFeatured([]);
    }
  }, []);

  useEffect(() => { loadFeatured(); }, [loadFeatured]);

  useEffect(() => {
    if (!q) { setResults(null); setTranslated([]); setSearching(false); return undefined; }
    let alive = true;
    setSearching(true); setResults(null); setTranslated([]); setDetail(null); setDownloaded(null);
    const t = setTimeout(() => {
      apiGet(`/api/trainers/search?q=${encodeURIComponent(q)}`).then((r) => {
        if (!alive) return;
        setResults(r.results || []);
        setTranslated(r.translated || []);
      }).catch((err) => {
        if (!alive) return;
        setResults([]);
        toast(err.message || "搜索失败", "err");
      }).finally(() => { if (alive) setSearching(false); });
    }, 450);
    return () => { alive = false; clearTimeout(t); };
  }, [q, tick, toast]);

  async function openDetail(url) {
    if (detailFor === url && detail) { setDetailFor(null); setDetail(null); return; }
    setDetailFor(url); setDetailLoading(true); setDetail(null); setDownloaded(null);
    try {
      const r = await apiPost("/api/trainers/detail", { url });
      setDetail(r.result);
      setTimeout(() => {
        const el = document.querySelector(".trainer-detail-inline");
        if (el && el.scrollIntoView) el.scrollIntoView({ behavior: "smooth", block: "nearest" });
      }, 80);
    } catch (err) {
      toast(err.message || "读取失败", "err");
      setDetailFor(null);
    } finally {
      setDetailLoading(false);
    }
  }

  async function download(file) {
    setBusy(file.url); setDownloaded(null);
    try {
      const r = await apiPost("/api/trainers/download", { url: file.url, name: file.name, referer: detail?.referer || detail?.url || "" });
      setDownloaded(r.result);
      toast(`已下载 ${r.result.name}`, "ok");
    } catch (err) {
      toast(err.message || "下载失败", "err");
    } finally {
      setBusy("");
    }
  }

  async function openUrl(url) {
    try { await apiPost("/api/trainers/open", { url }); } catch (err) { toast(err.message || "打开失败", "err"); }
  }

  async function openFolder() {
    try { await apiPost("/api/trainers/folder", {}); } catch (err) { toast(err.message || "打开失败", "err"); }
  }

  const list = q ? results : featured;

  return (
    <div className="stack trainers-stack">
      <div className="card card-wide">
        <div className="card-head">
          <div className="card-title"><span className="card-ico"><Icon name="wand" size={16} /></span>修改器搜索</div>
          <button type="button" className="ghost-btn small" onClick={openFolder}><Icon name="folder" size={13} /> 修改器文件夹</button>
        </div>
        <form className="field-row" onSubmit={(e) => { e.preventDefault(); if (q) setTick((t) => t + 1); }}>
          <input className="input" aria-label="搜索修改器" placeholder="输入游戏名（中文或英文），例如：赛博朋克 / Elden Ring" value={input} onChange={(e) => setInput(e.target.value)} />
          <button type="submit" className="primary-btn" disabled={searching || !q}>{searching ? <><Spinner size={13} /> 搜索中…</> : <><Icon name="search" size={14} /> 搜索</>}</button>
        </form>
        <p className="card-desc card-note">内置 Game Cheats Manager（dyang886/Game-Cheats-Manager）的完整修改器数据库（{featuredTotal} 条：风灵月影 / 小幸姐 / CT 脚本 / GCM 专属 / 社区上传），支持中文名和英文名搜索；风灵月影条目可直接下载，其余来源可点「作者主页」前往下载。下载的修改器保存在 data/trainers。</p>
      </div>

      {searching && (
        <div className="vl-loading"><Spinner size={16} /> 正在搜索修改器…</div>
      )}

      {!searching && q && results && results.length === 0 && (
        <div className="vl-empty">没有找到「{q}」的修改器{translated.length > 0 ? "（已尝试英文名：" + translated.map((t) => t.en).join("、") + "）" : ""}，换个关键词试试。</div>
      )}

      {!searching && !q && (
        <div className="vl-shelf-head">
          <h2>修改器库 · 随机推荐（{featuredTotal} 条）</h2>
          <button type="button" className="vl-link" onClick={loadFeatured}>换一批 <Icon name="refresh" size={13} /></button>
        </div>
      )}

      {!searching && list && list.length > 0 && (
        <div className="trainer-list">
          {q && translated.length > 0 && <div className="hint"><Icon name="info" size={13} /> 中文名匹配到：{translated.map((t) => `${t.name} → ${t.en}`).join("；")}</div>}
          {list.map((r) => (
            <React.Fragment key={r.url}>
              <div className={"trainer-row" + (detailFor === r.url ? " open" : "")}>
                {r.thumb ? <img className="trainer-thumb" src={r.thumb} alt="" loading="lazy" /> : <div className="trainer-thumb trainer-thumb-ph"><Icon name="wand" size={22} /></div>}
                <div className="trainer-info">
                  <div className="trainer-title">{r.title}</div>
                  <div className="trainer-sub"><span className="trainer-src">{r.source}</span>{r.author ? " · " + r.author : ""}{r.name_zh && r.game_name ? " · " + r.game_name : ""}{r.date ? " · " + r.date : ""}</div>
                </div>
                <div className="trainer-actions">
                  {r.url.startsWith("http") && <button type="button" className="ghost-btn small" onClick={() => openUrl(r.url)}><Icon name="globe" size={13} /> 打开网页</button>}
                  <button type="button" className="primary-btn small" onClick={() => openDetail(r.url)}><Icon name="search" size={13} /> {detailFor === r.url && detail ? "收起详情" : "查看详情"}</button>
                </div>
              </div>
              {detailFor === r.url && detailLoading && <div className="vl-loading trainer-detail-inline"><Spinner size={16} /> 正在读取修改器详情…</div>}
              {detailFor === r.url && detail && (
                <div className="card card-wide trainer-detail trainer-detail-inline">
                  <div className="card-head">
                    <div className="card-title"><span className="card-ico"><Icon name="wand" size={16} /></span>{detail.title || "修改器详情"}</div>
                    <div className="trainer-actions">
                      {detail.official_url && <button type="button" className="ghost-btn small" onClick={() => openUrl(detail.official_url)}><Icon name="globe" size={13} /> 作者主页</button>}
                      {detail.url.startsWith("http") && <button type="button" className="ghost-btn small" onClick={() => openUrl(detail.url)}><Icon name="globe" size={13} /> 打开网页</button>}
                      {detail.repo && <button type="button" className="ghost-btn small" onClick={() => openUrl(detail.repo)}><Icon name="globe" size={13} /> GitHub 仓库</button>}
                    </div>
                  </div>
                  <div className="trainer-meta">
                    {detail.source && <span>来源 {detail.source}</span>}
                    {detail.author && <span>作者 {detail.author}</span>}
                    {detail.updated && <span>版本 {detail.updated}</span>}
                    {detail.version && <span>游戏版本 {detail.version}</span>}
                    {detail.options && detail.options.length > 0 && <span>{detail.options.length} 项功能</span>}
                  </div>
                  {detail.note && <p className="card-desc card-note">{detail.note}</p>}
                  {detail.options && detail.options.length > 0 && (
                    <div className="trainer-options">
                      {detail.options.map((o, i) => <span className="chip" key={i}>{o}</span>)}
                    </div>
                  )}
                  {detail.files && detail.files.length > 0 && (
                    <div className="trainer-files">
                      {detail.files.map((f) => (
                        <div className="trainer-file" key={f.url}>
                          <div className="trainer-file-info">
                            <div className="trainer-file-name mono">{f.name}</div>
                            <div className="trainer-sub">{f.date} · {f.size} · 下载 {f.downloads}</div>
                          </div>
                          <button type="button" className="primary-btn small" onClick={() => download(f)} disabled={busy === f.url}>{busy === f.url ? <><Spinner size={12} /> 下载中…</> : <><Icon name="download" size={13} /> 下载</>}</button>
                        </div>
                      ))}
                    </div>
                  )}
                  {downloaded && (
                    <div className="vl-banner ok" role="status">
                      <Icon name="check" size={15} />
                      <div><strong>已下载 {downloaded.name}</strong><span className="mono">{downloaded.path}</span></div>
                    </div>
                  )}
                </div>
              )}
            </React.Fragment>
          ))}
        </div>
      )}
    </div>
  );
}

function fmtBytes(n) {
  if (n === null || n === undefined) return "";
  if (n < 1024) return n + " B";
  if (n < 1024 * 1024) return Math.round(n / 1024) + " KB";
  return (n / 1024 / 1024).toFixed(1) + " MB";
}

function PanelDownloaded({ toast }) {
  const [items, setItems] = useState(null);
  const [busy, setBusy] = useState("");
  const load = useCallback(async () => {
    try {
      const r = await apiGet("/api/trainers/downloaded");
      setItems(r.results || []);
    } catch (e) {
      setItems([]);
      toast(e.message || "读取失败", "err");
    }
  }, [toast]);
  useEffect(() => { load(); }, [load]);
  async function run(it) {
    try { await apiPost("/api/trainers/run", { path: it.path }); }
    catch (e) { toast(e.message || "启动失败", "err"); }
  }
  async function del(it) {
    setBusy(it.path);
    try {
      await apiPost("/api/trainers/delete", { path: it.path });
      toast(`已删除 ${it.name}`, "ok");
      await load();
    } catch (e) { toast(e.message || "删除失败", "err"); }
    finally { setBusy(""); }
  }
  async function openFolder() {
    try { await apiPost("/api/trainers/folder", {}); } catch (e) { toast(e.message || "打开失败", "err"); }
  }
  return (
    <div className="stack trainers-stack">
      <div className="card card-wide">
        <div className="card-head">
          <div className="card-title"><span className="card-ico"><Icon name="download" size={16} /></span>已下载的修改器{items ? ` · ${items.length} 个` : ""}</div>
          <div className="trainer-actions">
            <button type="button" className="ghost-btn small" onClick={load}><Icon name="refresh" size={13} /> 刷新</button>
            <button type="button" className="ghost-btn small" onClick={openFolder}><Icon name="folder" size={13} /> 修改器文件夹</button>
          </div>
        </div>
        <p className="card-desc card-note">从「修改器」页下载的文件都保存在 data/trainers，这里可以直接启动、打开所在文件夹或删除。</p>
      </div>
      {items === null && <div className="vl-loading"><Spinner size={16} /> 正在读取已下载的修改器…</div>}
      {items && items.length === 0 && <div className="vl-empty">还没有下载过修改器，去「修改器」页搜索并下载吧。</div>}
      {items && items.length > 0 && (
        <div className="trainer-list">
          {items.map((it) => (
            <div className="trainer-row" key={it.path}>
              <div className="trainer-thumb trainer-thumb-ph"><Icon name="file" size={22} /></div>
              <div className="trainer-info">
                <div className="trainer-title">{it.name}</div>
                <div className="trainer-sub"><span className="trainer-src">{it.ext ? it.ext.toUpperCase() : "文件"}</span> · {fmtBytes(it.size)} · {new Date(it.mtime * 1000).toLocaleString()}</div>
              </div>
              <div className="trainer-actions">
                <button type="button" className="ghost-btn small" onClick={() => run(it)}><Icon name="play" size={13} /> 启动</button>
                <button type="button" className="ghost-btn small danger-text" onClick={() => del(it)} disabled={busy === it.path}><Icon name="trash" size={13} /> 删除</button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function PanelSettings({ state, onChanged, toast }) {
  const s = state.settings;
  const [path, setPath] = useState(s.steamPath || state.steam.path || "");
  const [busy, setBusy] = useState("");
  useEffect(() => { setPath(s.steamPath || state.steam.path || ""); }, [s.steamPath, state.steam.path]);

  async function savePath() {
    setBusy("path");
    try {
      const r = await apiPost("/api/settings", { steamPath: path });
      onChanged(r, null);
      toast("Steam 路径已保存", "ok");
    } catch (e) { toast(e.message || "保存失败", "err"); }
    finally { setBusy(""); }
  }
  async function detect() {
    setBusy("detect");
    try {
      const r = await apiPost("/api/steam/detect", {});
      if (r.path) { setPath(r.path); onChanged(r.state, null); toast("检测到 Steam 目录：" + r.path, "ok"); }
      else toast("没有找到 Steam 目录，请手动填写", "warn");
    } catch (e) { toast(e.message || "探测失败", "err"); }
    finally { setBusy(""); }
  }
  async function refreshKeys() {
    setBusy("keys");
    try {
      const r = await apiPost("/api/keys/refresh", {});
      onChanged(r.state, null);
      toast(`密钥库已刷新：${r.keys.keysCount.toLocaleString()} 条密钥`, "ok");
    } catch (e) { toast(e.message || "刷新失败", "err"); }
    finally { setBusy(""); }
  }
  async function patch(p) {
    try {
      const r = await apiPost("/api/settings", p);
      onChanged(r, null);
    } catch (e) { toast(e.message || "保存失败", "err"); }
  }
  async function toggleBridge(enabled) {
    setBusy("bridge");
    try {
      const r = await apiPost("/api/bridge/toggle", { enabled });
      onChanged(r.state, null);
      toast(enabled ? "桥接已启动 · 127.0.0.1:27361" : "桥接已停止", "ok");
    } catch (e) { toast(e.message || "操作失败", "err"); }
    finally { setBusy(""); }
  }

  return (
    <div className="stack settings-stack">
      <div className="card card-wide">
        <div className="card-head"><div className="card-title"><span className="card-ico"><Icon name="folder" size={16} /></span>Steam 目录</div></div>
        <div className="field-row">
          <input className="input mono" aria-label="Steam 路径" value={path} onChange={(e) => setPath(e.target.value)} placeholder="例如 D:\Steam" />
          <button type="button" className="ghost-btn" onClick={savePath} disabled={busy === "path"}>{busy === "path" ? <Spinner size={13} /> : "保存"}</button>
          <button type="button" className="ghost-btn" onClick={detect} disabled={busy === "detect"}>{busy === "detect" ? <Spinner size={13} /> : "自动探测"}</button>
        </div>
        <div className="hint"><Icon name="info" size={13} /> Lua 写入 {state.steam.luaDir || "（未检测到）"}，禁用时移动到 Disable 子目录。</div>
      </div>

      <div className="card">
        <div className="card-head">
          <div className="card-title"><span className="card-ico"><Icon name="lock" size={16} /></span>密钥库</div>
          <Toggle checked={!!s.autoRefreshKeys} onChange={(v) => patch({ autoRefreshKeys: v })} label="自动刷新密钥库" />
        </div>
        <div className="kv-grid">
          <div className="kv"><div className="kv-k">上次更新</div><div className="kv-v">{state.keys.updated}</div></div>
          <div className="kv"><div className="kv-k">Depot 密钥</div><div className="kv-v mono">{state.keys.keysCount.toLocaleString()} 条</div></div>
          <div className="kv"><div className="kv-k">App Token</div><div className="kv-v mono">{state.keys.tokensCount.toLocaleString()} 条</div></div>
        </div>
        <div className="btn-row">
          <button type="button" className="ghost-btn" onClick={refreshKeys} disabled={busy === "keys"}>{busy === "keys" ? <><Spinner size={13} /> 刷新中…</> : <><Icon name="refresh" size={14} /> 立即刷新</>}</button>
        </div>
        <p className="card-desc card-note">来源：api.993499094.xyz 社区公共列表，本地缓存于 data/cache/v1；开启自动刷新后，启动时缓存超过 24 小时会自动更新。</p>
      </div>

      <div className="card">
        <div className="card-head"><div className="card-title"><span className="card-ico"><Icon name="globe" size={16} /></span>下载与镜像</div></div>
        <div className="opt-row">
          <div><div className="opt-title">GitHub 镜像</div><div className="opt-sub">用于内核包与签名配置下载，直连永远第一位</div></div>
          <select className="select" aria-label="GitHub 镜像" value={s.mirror} onChange={(e) => patch({ mirror: e.target.value })}>
            <option value="direct">直连优先</option>
            <option value="gh-proxy.com">gh-proxy.com</option>
            <option value="gh-proxy.org">gh-proxy.org</option>
          </select>
        </div>
        <p className="card-desc card-note">下载内核包与签名配置时会依次尝试直连、gh-proxy.com、gh-proxy.org，某个源失败会自动换下一个。</p>
      </div>

      <div className="card">
        <div className="card-head"><div className="card-title"><span className="card-ico"><Icon name="zap" size={16} /></span>商店页一键入库</div><Toggle checked={!!state.bridge.enabled} onChange={toggleBridge} label="商店页一键入库" disabled={busy === "bridge"} /></div>
        <p className="card-desc">开启后在本机 127.0.0.1:27361 启动桥接服务，接受 POST /api/import（appid 或 Steam 商店链接）直接生成 Lua。</p>
        <div className="btn-row">
          <span className={"pill " + (state.bridge.running ? "ok" : "neutral")}><span className={"dot " + (state.bridge.running ? "ok" : "idle")} />{state.bridge.running ? "桥接运行中 · 127.0.0.1:27361" : "桥接未运行"}</span>
          {state.bridge.last && <span className="hint" style={{ marginTop: 0 }}>最近：{state.bridge.last}</span>}
        </div>
      </div>

      <div className="card">
        <div className="card-head">
          <div className="card-title"><span className="card-ico"><Icon name="cloud" size={16} /></span>后台运行</div>
          <Toggle checked={s.runInBackground !== false} onChange={(v) => patch({ runInBackground: v })} label="关闭窗口后后台运行" />
        </div>
        <p className="card-desc card-note">开启后点窗口的 × 会隐藏到系统托盘，入库、桥接与清单监听继续在后台运行；双击托盘图标或再次打开桌面快捷方式可重新显示，托盘菜单里可以退出。关闭后点 × 直接退出程序。</p>
      </div>

      <div className="card card-wide">
        <div className="card-head"><div className="card-title"><span className="card-ico"><Icon name="info" size={16} /></span>关于</div></div>
        <p className="card-desc card-note">SteamLuaManager（路线 B：自研管理端 + 复用 OpenSteamTool 内核）。内核由 OpenSteamTool 提供（GPL-3.0）；密钥库与取码上游为社区公共资源；仅用于个人学习与已拥有内容的离线管理。</p>
      </div>
    </div>
  );
}

/* ---------------- App ---------------- */

function App() {
  const [state, setState] = useState(null);
  const [library, setLibrary] = useState({ installed: [], recent: [] });
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [query, setQuery] = useState("");
  const [results, setResults] = useState(null);
  const [searching, setSearching] = useState(false);
  const [page, setPage] = useState("home");
  const [selectedId, setSelectedId] = useState(null);
  const [selectedSummary, setSelectedSummary] = useState(null);
  const [toasts, setToasts] = useState([]);
  const [heroLogoOk, setHeroLogoOk] = useState(true);
  const searchRef = useRef(null);
  const toastId = useRef(1);

  const toast = useCallback((text, kind = "ok") => {
    const id = toastId.current++;
    setToasts((ts) => [...ts, { id, text, kind }]);
    setTimeout(() => setToasts((ts) => ts.filter((t) => t.id !== id)), 3200);
  }, []);

  const refresh = useCallback(async () => {
    try {
      const [st, lib] = await Promise.all([apiGet("/api/state"), apiGet("/api/library")]);
      setState(st);
      setLibrary(lib);
      setLoadError("");
    } catch (e) {
      setLoadError(e.message || "无法连接本地服务");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  const onChanged = useCallback((st, lib) => {
    if (st) setState(st);
    if (lib) setLibrary(lib);
  }, []);

  useEffect(() => {
    const q = query.trim();
    if (!q || page === "trainers") { setResults(null); setSearching(false); return; }
    setSearching(true);
    let alive = true;
    const t = setTimeout(() => {
      apiGet(`/api/search?q=${encodeURIComponent(q)}`).then((r) => {
        if (alive) setResults(r.results || []);
      }).catch((e) => { if (alive) { setResults([]); toast(e.message || "搜索失败", "err"); } })
        .finally(() => { if (alive) setSearching(false); });
    }, 380);
    return () => { alive = false; clearTimeout(t); };
  }, [query, page, toast]);

  useEffect(() => { setHeroLogoOk(true); }, [library.installed[0]?.appid, library.recent[0]?.appid]);

  const installed = library.installed || [];
  const recent = library.recent || [];
  const hero = installed[0] || recent[0] || null;
  const allGames = useMemo(() => {
    const seen = new Set();
    const out = [];
    for (const g of [...installed, ...recent]) {
      if (seen.has(g.appid)) continue;
      seen.add(g.appid);
      out.push(g);
    }
    return out;
  }, [installed, recent]);

  const [recommend, setRecommend] = useState([]);
  const [recLoading, setRecLoading] = useState(false);
  const loadRecommend = useCallback(async () => {
    setRecLoading(true);
    try {
      const r = await apiGet("/api/recommend?count=10");
      setRecommend(r.results || []);
    } catch (e) {
      setRecommend([]);
    } finally {
      setRecLoading(false);
    }
  }, []);
  useEffect(() => { loadRecommend(); }, [loadRecommend]);

  const [importJob, setImportJob] = useState(null);
  const runImport = useCallback(async (appid, opts = {}) => {
    const found = [...(library.installed || []), ...(library.recent || []), ...(results || [])].find((g) => g.appid === appid) || null;
    const started = Date.now();
    setImportJob({ appid, name: found?.name || `App ${appid}`, busy: true, steps: [], started });
    try {
      const r = await apiPost("/api/steam/import", { appid, includeDlc: opts.includeDlc !== false, pin: !!opts.pin, nameComment: opts.nameComment !== false });
      const jobId = r.job?.id;
      if (!jobId) throw new Error("任务创建失败");
      let job = r.job;
      while (job.busy) {
        await new Promise((res) => setTimeout(res, 600));
        job = await apiGet(`/api/steam/import/status?id=${encodeURIComponent(jobId)}`);
        setImportJob({ appid, name: job.name || found?.name || `App ${appid}`, busy: true, steps: job.steps || [], started });
      }
      setImportJob({ appid, name: job.name || found?.name || `App ${appid}`, busy: false, ok: job.ok, steps: job.steps || [], error: job.error || "" });
      if (job.state || job.library) onChanged(job.state, job.library);
      toast(job.ok ? `${job.name} 已入库到 Steam` : `${job.name} 已写入，但有提示`, job.ok ? "ok" : "warn");
    } catch (e) {
      setImportJob({ appid, name: found?.name || `App ${appid}`, busy: false, ok: false, steps: [], error: e.message || "入库失败" });
    }
  }, [library, results, onChanged, toast]);

  const openGame = useCallback((appid) => {
    const found = [...(library.installed || []), ...(library.recent || []), ...(results || [])].find((g) => g.appid === appid) || null;
    setSelectedSummary(found);
    setSelectedId(appid);
  }, [library, results]);
  const focusSearch = () => { searchRef.current && searchRef.current.focus(); };

  const rail = [
    ["home", "首页", "home"],
    ["library", "已入库", "imported"],
    ["file", "清单", "manifest"],
    ["hex", "内核", "kernel"],
    ["wand", "修改器", "trainers"],
    ["download", "已下载", "downloaded"],
    ["settings", "设置", "settings"],
  ];

  if (loading) {
    return <div className="app"><div className="vl-main"><div className="vl-loading" style={{ flex: 1 }}><Spinner size={18} /> 正在启动 SteamLuaManager…</div></div></div>;
  }

  return (
    <div className="app">
      <div className="vl-glow vl-glow-1" />
      <div className="vl-glow vl-glow-2" />
      <div className="vl-glow vl-glow-3" />

      <aside className="vl-rail">
        <div className="vl-logo" title="SteamLuaManager">
          <svg viewBox="0 0 256 256" width="34" height="34" aria-hidden="true">
            <defs>
              <linearGradient id="lg1" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#8b5cf6" /><stop offset="1" stopColor="#ec4899" /></linearGradient>
              <linearGradient id="lg2" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#c4b5fd" /><stop offset="1" stopColor="#f9a8d4" /></linearGradient>
            </defs>
            <rect x="8" y="8" width="240" height="240" rx="56" fill="#14121f" />
            <path d="M128 34l82 47v94l-82 47-82-47V81z" fill="none" stroke="url(#lg1)" strokeWidth="14" strokeLinejoin="round" />
            <circle cx="112" cy="146" r="26" fill="none" stroke="url(#lg2)" strokeWidth="12" />
            <circle cx="112" cy="146" r="7" fill="#f9a8d4" />
            <path d="M112 120V88" stroke="url(#lg2)" strokeWidth="12" strokeLinecap="round" />
            <path d="M128 134l30-16" stroke="url(#lg2)" strokeWidth="12" strokeLinecap="round" />
            <circle cx="166" cy="114" r="14" fill="url(#lg1)" />
          </svg>
        </div>
        {rail.map(([icon, label, target]) => (
          <button type="button" key={icon} className={"vl-rail-btn" + (page === target ? " on" : "")} title={label} aria-label={label} onClick={() => { setPage(target); setSelectedId(null); }}>
            <Icon name={icon} size={19} />
          </button>
        ))}
        <div className="vl-rail-spacer" />
        <button type="button" className="vl-rail-btn" onClick={refresh} title="刷新" aria-label="刷新"><Icon name="refresh" size={18} /></button>
      </aside>

      <div className="vl-main">
        <header className="vl-top">
          {page === "trainers" ? (
            <div className="vl-top-title"><Icon name="wand" size={16} /> 修改器</div>
          ) : (
            <div className="vl-search">
              <Icon name="search" size={16} />
              <input ref={searchRef} aria-label="搜索游戏" placeholder="搜索游戏名或输入 AppID，回车开始入库…" value={query} onChange={(e) => { setQuery(e.target.value); setPage("home"); }} />
              {searching && <Spinner size={14} />}
            </div>
          )}
          <div className="vl-top-right">
            <span className="vl-chip"><span className={"dot " + (state.kernel.enabled ? "ok" : state.kernel.installed ? "warn" : "idle")} />内核 {state.kernel.installed ? (state.kernel.enabled ? "运行中" : "已禁用") : "未安装"}</span>
            <span className="vl-chip">密钥库 {state.keys.updated}</span>
            <button type="button" className="vl-cta" onClick={() => { setPage("imported"); setSelectedId(null); }}><Icon name="library" size={15} /> 已入库</button>
          </div>
        </header>

        <main className="vl-scroll">
          {loadError && (
            <div className="setup-banner"><Icon name="alert" size={18} /><div><strong>无法连接本地服务</strong><span>{loadError}</span></div><button type="button" className="ghost-btn small" onClick={refresh}>重试</button></div>
          )}
          {!state.steam.detected && (
            <div className="setup-banner">
              <Icon name="alert" size={18} />
              <div><strong>未检测到 Steam 目录</strong><span>请先在设置里指定 Steam 安装目录，否则无法写入 config/lua。</span></div>
              <button type="button" className="ghost-btn small" onClick={() => setPage("settings")}>打开设置</button>
            </div>
          )}
          {state.steam.detected && !state.kernel.enabled && (
            <div className="setup-banner">
              <Icon name="alert" size={18} />
              <div>
                <strong>{state.kernel.installed ? "OpenSteamTool 内核未启用" : "尚未安装 OpenSteamTool 内核"}</strong>
                <span>{state.kernel.installed ? "入库后游戏不会出现在 Steam 库中，启用内核并重启 Steam 即可。" : "入库后游戏不会出现在 Steam 库中，先安装内核再重启 Steam。"}</span>
              </div>
              <button type="button" className="ghost-btn small" onClick={() => setPage("kernel")}>{state.kernel.installed ? "去启用内核" : "去安装内核"}</button>
            </div>
          )}

          {page === "home" && (
            <>
          {!query && (
            <section className="vl-hero">
              {hero ? (
                <>
                  <Art appid={hero.appid} kind="hero" className="vl-hero-art" />
                  <div className="vl-hero-shade" />
                  <Art appid={hero.appid} kind="poster" className="vl-hero-poster" />
                  <div className="vl-hero-body">
                    <div className="vl-hero-kicker"><span className="dot ok" /> {hero.installed ? "最近入库" : "最近查看"}</div>
                    {heroLogoOk ? (
                      <LogoArt appid={hero.appid} alt={hero.name} className="vl-hero-logo" onFail={() => setHeroLogoOk(false)} />
                    ) : null}
                    {!heroLogoOk && <h1>{hero.name}</h1>}
                    <div className="vl-hero-en">{hero.en || hero.name}</div>
                    <div className="vl-hero-meta">
                      <span>AppID {hero.appid}</span>
                      <span>{hero.depots} depots</span>
                      <span>{hero.dlc} DLC</span>
                      {hero.installed && <span>{hero.installed.enabled ? "已启用" : "已禁用"}</span>}
                    </div>
                    <div className="vl-hero-actions">
                      <button type="button" className="vl-cta big" onClick={() => runImport(hero.appid)}><Icon name="zap" size={16} /> 入库到 Steam</button>
                      <button type="button" className="vl-btn glass" onClick={() => openGame(hero.appid)}>查看详情</button>
                    </div>
                  </div>
                </>
              ) : (
                <div className="vl-hero-empty">
                  <div className="vl-hero-kicker"><span className="dot ok" /> SteamLuaManager</div>
                  <h1>搜索游戏，一键入库</h1>
                  <p>输入游戏名或 AppID，自动补全 depot 密钥、DLC 与 manifest，写入 Steam 的 config/lua 目录即可在库里看到。</p>
                  <div className="vl-hero-actions">
                    <button type="button" className="vl-cta big" onClick={focusSearch}><Icon name="search" size={16} /> 搜索游戏</button>
                    <button type="button" className="vl-btn glass" onClick={() => setPage("settings")}>检查设置</button>
                  </div>
                </div>
              )}
            </section>
          )}

          {!query && (
            <section className="vl-shelf">
              <div className="vl-shelf-head">
                <h2>随机推荐</h2>
                <button type="button" className="vl-link" onClick={loadRecommend} disabled={recLoading}>{recLoading ? "换一批中…" : "换一批"} <Icon name="refresh" size={13} /></button>
              </div>
              {recLoading && recommend.length === 0 ? (
                <div className="vl-loading"><Spinner size={16} /> 正在挑选推荐游戏…</div>
              ) : recommend.length === 0 ? (
                <div className="vl-empty">暂时没有推荐，点「换一批」重试。</div>
              ) : (
                <div className="vl-row">
                  {recommend.map((g) => (
                    <div key={g.appid} className="vl-card vl-rec" role="button" tabIndex={0} onClick={() => openGame(g.appid)} onKeyDown={(e) => { if (e.key === "Enter") openGame(g.appid); }}>
                      <div className="vl-rec-poster">
                        <Art appid={g.appid} kind="poster" className="vl-card-poster" />
                        <button type="button" className="vl-rec-import" title="一键入库到 Steam" onClick={(e) => { e.stopPropagation(); runImport(g.appid); }}><Icon name="zap" size={12} /> 入库到 Steam</button>
                      </div>
                      <div className="vl-card-name">{g.name}</div>
                      <div className="vl-card-sub">{g.installed ? "已入库" : g.discount ? `-${g.discount}%` : g.price ? `¥${g.price}` : "免费 / 未定价"}</div>
                    </div>
                  ))}
                </div>
              )}
            </section>
          )}

          {!query && (
            <section className="vl-shelf">
              <div className="vl-shelf-head">
                <h2>最近入库</h2>
                <div className="vl-shelf-tools">
                  <span className="vl-count">{installed.length > 6 ? `最近 6 个 · 共 ${installed.length} 个` : `${installed.length} 个`}</span>
                  {installed.length > 0 && <button type="button" className="vl-link" onClick={() => { setPage("imported"); setSelectedId(null); }}>查看全部 <Icon name="arrow" size={13} /></button>}
                </div>
              </div>
              {installed.length === 0 ? (
                <div className="vl-empty">还没有入库的游戏，在上方搜索框输入游戏名或 AppID，或在「随机推荐」里点一个开始。</div>
              ) : (
                <div className="vl-grid vl-grid-rec">
                  {installed.slice(0, 6).map((g) => (
                    <button type="button" key={g.appid} className="vl-tile vl-tile-bg" onClick={() => openGame(g.appid)}>
                      <Art appid={g.appid} kind="hero" className="vl-tile-bg-art" />
                      <div className="vl-tile-bg-shade" />
                      <div className="vl-tile-bg-body">
                        <div className="vl-tile-bg-text">
                          <div className="vl-tile-name">{g.name}</div>
                          <div className="vl-tile-sub">{g.appid} · {g.depots} depots{g.dlc ? " · " + g.dlc + " DLC" : ""}</div>
                        </div>
                        <StatusPill installed={g.installed} />
                      </div>
                    </button>
                  ))}
                </div>
              )}
            </section>
          )}

          {query && (
            <section className="vl-shelf">
              <div className="vl-shelf-head">
                <h2>搜索结果</h2>
                <span className="vl-count">{searching ? "搜索中…" : (results ? results.length + " 个" : "")}</span>
              </div>
              {searching && !results ? (
                <div className="vl-loading"><Spinner size={16} /> 正在搜索 Steam 商店…</div>
              ) : results && results.length === 0 ? (
                <div className="vl-empty">没有找到「{query}」<button type="button" className="vl-link" onClick={() => setQuery("")}>清除搜索</button></div>
              ) : (
                <div className="vl-grid">
                  {(results || []).map((g) => (
                    <div key={g.appid} role="button" tabIndex={0} className={"vl-tile" + (g.installed ? "" : " dim")} onClick={() => openGame(g.appid)} onKeyDown={(e) => { if (e.key === "Enter") openGame(g.appid); }}>
                      <Art appid={g.appid} kind="poster" className="vl-tile-poster" />
                      <div className="vl-tile-body">
                        <div className="vl-tile-name">{g.name}</div>
                        <div className="vl-tile-sub">{g.appid}{g.depots != null ? " · " + g.depots + " depots" : ""}{g.dlc != null ? " · " + g.dlc + " DLC" : ""}</div>
                        <div className="vl-tile-actions">
                          <StatusPill installed={g.installed ? { enabled: true } : null} />
                          <button type="button" className="vl-tile-import" title="一键入库到 Steam" onClick={(e) => { e.stopPropagation(); runImport(g.appid); }}><Icon name="zap" size={12} /> 入库到 Steam</button>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>
          )}
            </>
          )}

          {page === "imported" && (
            <div className="vl-page wide">
              <div className="vl-page-head">
                <div>
                  <h1 className="vl-page-title">已入库</h1>
                  <div className="vl-page-sub">{installed.length} 个游戏 · 已启用 {installed.filter((g) => g.installed.enabled).length} 个 · 已禁用 {installed.filter((g) => !g.installed.enabled).length} 个</div>
                </div>
              </div>
              <PanelImported library={library} onOpen={(id) => setSelectedId(id)} onChanged={onChanged} toast={toast} />
            </div>
          )}
          {page === "manifest" && (
            <div className="vl-page">
              <div className="vl-page-head">
                <div>
                  <h1 className="vl-page-title">清单</h1>
                  <div className="vl-page-sub">ManifestHub 与取码上游</div>
                </div>
              </div>
              <PanelManifest state={state} onChanged={onChanged} toast={toast} />
            </div>
          )}
          {page === "kernel" && (
            <div className="vl-page">
              <div className="vl-page-head">
                <div>
                  <h1 className="vl-page-title">内核</h1>
                  <div className="vl-page-sub">OpenSteamTool 内核</div>
                </div>
              </div>
              <PanelKernel state={state} onChanged={onChanged} toast={toast} />
            </div>
          )}
          {page === "trainers" && (
            <div className="vl-page wide">
              <div className="vl-page-head">
                <div>
                  <h1 className="vl-page-title">修改器</h1>
                  <div className="vl-page-sub">搜索风灵月影（FLiNG）修改器 · 与 Game Cheats Manager 同源</div>
                </div>
              </div>
              <PanelTrainers toast={toast} />
            </div>
          )}
          {page === "downloaded" && (
            <div className="vl-page wide">
              <div className="vl-page-head">
                <div>
                  <h1 className="vl-page-title">已下载</h1>
                  <div className="vl-page-sub">已下载的修改器文件 · 可直接启动或删除</div>
                </div>
              </div>
              <PanelDownloaded toast={toast} />
            </div>
          )}
          {page === "settings" && (
            <div className="vl-page">
              <div className="vl-page-head">
                <div>
                  <h1 className="vl-page-title">设置</h1>
                  <div className="vl-page-sub">路径、密钥库与外观</div>
                </div>
              </div>
              <PanelSettings state={state} onChanged={onChanged} toast={toast} />
            </div>
          )}
        </main>
      </div>

      {selectedId && (
        <GameDrawer appid={selectedId} initial={selectedSummary} onClose={() => { setSelectedId(null); setSelectedSummary(null); }} onChanged={onChanged} toast={toast} onImport={runImport} />
      )}

      {importJob && (
        <ImportModal job={importJob} onClose={() => setImportJob(null)} onOpenKernel={() => { setImportJob(null); setSelectedId(null); setPage("kernel"); }} />
      )}

      <ToastStack toasts={toasts} />
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
