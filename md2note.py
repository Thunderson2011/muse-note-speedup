#!/usr/bin/env python3
import argparse, html, json, re, sys
from pathlib import Path

IMG_RE = re.compile(r"^【画像:\s*(.+?)(?:\s*\|\s*(.*?))?】$")
LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")


def parse(text):
    meta, body = {}, text
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            for line in text[4:end].splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
            body = text[end + 5:]
    blocks, para = [], []

    def flush():
        if para:
            blocks.append(("p", "\n".join(para)))
            para.clear()

    for raw in body.splitlines():
        s = raw.strip()
        if not s:
            flush()
            continue
        if s == "---":
            flush()
            blocks.append(("hr", ""))
            continue
        m = IMG_RE.match(s)
        if m:
            flush()
            blocks.append(("img", (m.group(1).strip(), (m.group(2) or "").strip())))
            continue
        if s.startswith("### "):
            flush()
            blocks.append(("h3", s[4:].strip()))
            continue
        if s.startswith("## ") or s.startswith("# "):
            flush()
            blocks.append(("h2", s.lstrip("#").strip()))
            continue
        if s.startswith("> "):
            flush()
            blocks.append(("quote", s[2:].strip()))
            continue
        if s.startswith("- ") or s.startswith("* "):
            flush()
            blocks.append(("li", s[2:].strip()))
            continue
        para.append(s)
    flush()
    return meta, blocks


def inline_html(s):
    s = html.escape(s, quote=False)
    s = LINK_RE.sub(r'<a href="\2">\1</a>', s)
    s = BOLD_RE.sub(r"<strong>\1</strong>", s)
    return s.replace("\n", "<br>")


def plain(s):
    s = LINK_RE.sub(r"\1", s)
    return BOLD_RE.sub(r"\1", s).replace("\n", "")


def to_html(blocks):
    out, in_list = [], False
    for kind, val in blocks:
        if kind == "li":
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline_html(val)}</li>")
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        if kind == "p":
            out.append(f"<p>{inline_html(val)}</p>")
        elif kind == "h2":
            out.append(f"<h2>{inline_html(val)}</h2>")
        elif kind == "h3":
            out.append(f"<h3>{inline_html(val)}</h3>")
        elif kind == "quote":
            out.append(f"<blockquote>{inline_html(val)}</blockquote>")
        elif kind == "hr":
            out.append("<hr>")
        elif kind == "img":
            out.append(f"<p>【画像: {html.escape(val[0])}】</p>")
    if in_list:
        out.append("</ul>")
    return "".join(out)


def to_paste(blocks):
    lines = []
    for i, (kind, val) in enumerate(blocks):
        if kind == "p":
            lines.append(val)
        elif kind == "h2":
            lines.append(f"## {val}")
        elif kind == "h3":
            lines.append(f"### {val}")
        elif kind == "quote":
            lines.append(f"> {val}")
        elif kind == "li":
            lines.append(f"- {val}")
        elif kind == "hr":
            lines.append("---")
        elif kind == "img":
            marker = f"【画像: {val[0]}】"
            # Append marker to previous paragraph so no empty paragraph remains
            # after image insertion + marker deletion (verified 2026-12-14).
            if i > 0 and blocks[i-1][0] == "p" and lines and lines[-1] == "" and len(lines) >= 2:
                lines[-2] = lines[-2] + marker
                continue
            lines.append(marker)
        nxt = blocks[i + 1][0] if i + 1 < len(blocks) else None
        if not (kind == "li" and nxt == "li"):
            lines.append("")
    return "\n".join(lines).strip() + "\n"


def api_script(title, body_html, char_count, account=''):
    def esc(s):
        return "".join(c if ord(c) < 128 else "\\u%04x" % ord(c) for c in s)

    t, b = esc(title), esc(body_html)
    return (
        "javascript:void(async()=>{const out=[];const log=(...a)=>out.push(a.join(' '));"
        "try{const j=async(m,u,body)=>{const r=await fetch(u,{method:m,credentials:'include',"
        "headers:{'Content-Type':'application/json','X-Requested-With':'XMLHttpRequest'},"
        "body:body?JSON.stringify(body):undefined});return{status:r.status,json:await r.json().catch(()=>null)};};"
        "const me=await j('GET','https://note.com/api/v2/current_user');"
        "log('current_user',me.status,me.json&&me.json.data&&me.json.data.urlname);"
        + (f"if(!me.json||!me.json.data||me.json.data.urlname!=='{account}')"
           "{log('ABORT account mismatch');throw 0;}" if account else
           "if(!me.json||!me.json.data||!me.json.data.urlname){log('ABORT not logged in');throw 0;}")
        + f"const t='{t}';const body='{b}';"
        "const c=await j('POST','https://note.com/api/v1/text_notes',"
        "{body:'<p></p>',body_length:0,name:t,index:false,is_lead_form:false});"
        "log('create',c.status,c.json&&c.json.data&&c.json.data.key);"
        "const id=c.json.data.id,key=c.json.data.key;"
        "const s=await j('POST','https://note.com/api/v1/text_notes/draft_save?id='+id+'&is_temp_saved=true',"
        f"{{name:t,body:body,body_length:{char_count},index:false,is_lead_form:false}});"
        "log('draft_save',s.status);"
        "const back=await j('GET','https://note.com/api/v3/notes/'+key);"
        "log('readback',back.status,back.json&&back.json.data&&back.json.data.status);"
        "log('key',key);"
        "}catch(e){log('ERROR',String(e&&e.message||e));}"
        "document.title='NOTE_API_DONE';const pre=document.createElement('pre');"
        "pre.textContent=out.join('\\n');document.body.appendChild(pre);})()"
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--out", default=".")
    args = ap.parse_args()
    text = Path(args.input).read_text(encoding="utf-8")
    meta, blocks = parse(text)
    title = meta.get("title", "")
    if not title:
        sys.exit("front matter title is required")
    body_html = to_html(blocks)
    texts = [plain(v) for k, v in blocks if k in ("p", "h2", "h3", "quote", "li")]
    expected = {
        "title": title,
        "tags": [t.strip() for t in meta.get("tags", "").split(",") if t.strip()],
        "paragraphs": sum(1 for k, _ in blocks if k == "p"),
        "h2": sum(1 for k, _ in blocks if k == "h2"),
        "h3": sum(1 for k, _ in blocks if k == "h3"),
        "list_items": sum(1 for k, _ in blocks if k == "li"),
        "quotes": sum(1 for k, _ in blocks if k == "quote"),
        "images": [{"path": v[0], "caption": v[1]} for k, v in blocks if k == "img"],
        "char_count": sum(len(t) for t in texts),
        "first_marker": texts[0] if texts else "",
        "middle_marker": texts[len(texts) // 2] if texts else "",
        "last_marker": texts[-1] if texts else "",
    }
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "paste.md").write_text(to_paste(blocks), encoding="utf-8")
    (out / "body.html").write_text(body_html, encoding="utf-8")
    (out / "expected.json").write_text(
        json.dumps(expected, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "api-script.js").write_text(
        api_script(title, body_html, expected["char_count"], meta.get("account", "")), encoding="utf-8")
    print(json.dumps(expected, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
