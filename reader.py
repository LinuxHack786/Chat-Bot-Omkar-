"""Find out what a file is, and pull readable content from it (all in memory)."""
import io, zipfile

TEXT_EXT = ("txt py js ts json md csv html css xml yml yaml ini cfg log sh java c cpp h php go rs kt "
            "sql env toml bat srt jsx tsx").split()
AI_MIME = {"pdf": "application/pdf", "jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png",
           "webp": "image/webp", "mp3": "audio/mp3", "wav": "audio/wav", "ogg": "audio/ogg",
           "mp4": "video/mp4", "webm": "video/webm"}
LIMIT = 60000

def ext(name):
    return name.rsplit(".", 1)[-1].lower() if "." in name else ""

def kind(name, data):
    for magic, label in ((b"%PDF", "PDF document"), (b"PK\x03\x04", "ZIP archive"), (b"Rar!", "RAR archive"),
                         (b"7z\xbc\xaf", "7z archive"), (b"\x89PNG", "PNG image"), (b"\xff\xd8", "JPEG image"),
                         (b"MZ", "Windows program"), (b"\x7fELF", "Linux program"), (b"GIF8", "GIF image")):
        if data.startswith(magic):
            special = {"apk": "Android app", "docx": "Word document", "xlsx": "Excel sheet",
                       "pptx": "PowerPoint", "jar": "Java app"}
            return special.get(ext(name), label) if label == "ZIP archive" else label
    return f"{ext(name).upper() or 'Unknown'} file"

def zip_list(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        files = [i for i in z.infolist() if not i.is_dir()]
    lines = [f"{i.filename} ({i.file_size / 1024:.1f} KB)" for i in files[:30]]
    more = f"\n...and {len(files) - 30} more" if len(files) > 30 else ""
    return f"{len(files)} files inside:\n" + "\n".join(lines) + more

def text_of(name, data):
    """Readable text, or None if this type has none."""
    if data.startswith(b"PK\x03\x04"):
        out, size = [], 0
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            out.append("Files: " + ", ".join(z.namelist()[:100]))
            for i in z.infolist():
                office = i.filename == "word/document.xml" or i.filename == "xl/sharedStrings.xml" \
                    or i.filename.startswith("ppt/slides/slide") and i.filename.endswith(".xml")
                if size >= LIMIT or i.flag_bits & 1 or not (office or ext(i.filename) in TEXT_EXT):
                    continue
                with z.open(i) as fp:
                    piece = fp.read(20000).decode("utf-8", "ignore")
                out.append(f"--- {i.filename} ---\n{piece}")
                size += len(piece)
        return "\n".join(out)[:LIMIT]
    if ext(name) in TEXT_EXT or (data and b"\0" not in data[:2000] and ext(name) not in AI_MIME):
        return data[:LIMIT].decode("utf-8", "ignore")
    return None
