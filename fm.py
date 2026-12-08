#!/data/data/com.termux/files/usr/bin/python
import os
import sys
import shutil
import curses
import subprocess
from datetime import datetime
from pathlib import Path

HOME = Path.home().resolve()
ANDROID = Path("/storage/emulated/0")
mode = "TERMUX"
cwd = HOME
selected = set()
clipboard = []
clip_root = HOME      # ruang asal item di clipboard (agar salin lintas ruang jalan)
cut_mode = False
index = 0
top = 0
filter_text = ""      # kata kunci pencarian nama (tombol /)
message = "Nexus FM siap"


def root():
    # Folder akar ruang aktif
    return HOME if mode == "TERMUX" else ANDROID


def trash_path():
    # Folder sampah di dalam ruang aktif (satu perangkat, jadi pindah cepat)
    return root() / ".nexus-trash"


def inside(path, base=None):
    # Cek apakah path berada di dalam base (default: ruang aktif)
    try:
        path = Path(path).resolve()
        base = Path(base or root()).resolve()
        path.relative_to(base)
        return True
    except (ValueError, OSError, RuntimeError):
        return False


def safe_path(path, base=None):
    # Aman = di dalam base dan bukan symlink
    path = Path(path)
    return inside(path, base) and not path.is_symlink()


def human(n):
    # Ubah byte jadi teks mudah dibaca
    n = float(n)
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{int(n)}B" if u == "B" else f"{n:.1f}{u}"
        n /= 1024
    return f"{n:.1f}TB"


def items():
    # Daftar isi folder aktif (folder dulu), sudah difilter kata kunci
    try:
        if not inside(cwd):
            return []
        out = [p for p in cwd.iterdir() if inside(p) and not p.is_symlink()]
        if filter_text:
            out = [p for p in out if filter_text.lower() in p.name.lower()]
        return sorted(out, key=lambda p: (not p.is_dir(), p.name.lower()))
    except (OSError, PermissionError):
        return []


def ask(stdscr, prompt):
    # Input teks di baris bawah
    try:
        curses.curs_set(1)
    except curses.error:
        pass
    h, w = stdscr.getmaxyx()
    y = max(0, h - 2)
    stdscr.move(y, 0)
    stdscr.clrtoeol()
    stdscr.addnstr(y, 0, prompt, max(1, w - 1))
    curses.echo()
    try:
        value = stdscr.getstr(
            y, min(len(prompt), w - 2), max(1, w - len(prompt) - 1)
        ).decode(errors="replace").strip()
    except (curses.error, UnicodeError):
        value = ""
    curses.noecho()
    try:
        curses.curs_set(0)
    except curses.error:
        pass
    return value


def confirm(stdscr, prompt):
    # Konfirmasi ringan (y / ya)
    return ask(stdscr, prompt + " [y/ya]: ").lower() in ("y", "ya")


def confirm_strict(stdscr, prompt):
    # Konfirmasi ketat untuk hapus permanen: harus ketik YA
    return ask(stdscr, prompt + " [ketik YA]: ") == "YA"


def external(stdscr, command, folder=None):
    # Jalankan program luar (nano, python, shell) lalu kembali ke FM
    curses.def_prog_mode()
    curses.endwin()
    try:
        subprocess.run(command, cwd=str(folder or cwd))
    except Exception as e:
        print(f"\nError: {e}")
        input("Enter untuk kembali...")
    curses.reset_prog_mode()
    stdscr.clear()
    stdscr.refresh()


def draw(stdscr, y, x, text, width, attr=0):
    # Gambar teks aman (tidak crash kalau layar kecil)
    h, w = stdscr.getmaxyx()
    if 0 <= y < h and 0 <= x < w:
        try:
            stdscr.addnstr(y, x, str(text), max(0, min(width, w - x - 1)), attr)
        except curses.error:
            pass


def move_to_trash(valid):
    # Pindahkan item ke .nexus-trash (bisa dikembalikan manual)
    ok = 0
    err = []
    t = trash_path()
    try:
        t.mkdir(exist_ok=True)
    except OSError as e:
        return f"Gagal buat sampah: {e}"
    for p in valid:
        try:
            if not safe_path(p) or p == t:
                continue
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            shutil.move(str(p), str(t / f"{stamp}_{p.name}"))
            ok += 1
        except Exception as e:
            err.append(f"{p.name} ({e})")
    selected.clear()
    msg = f"Masuk sampah: {ok} item"
    if err:
        msg += f"; gagal {len(err)}: {err[0]}"
    return msg


def perm_delete(stdscr, valid):
    # Hapus permanen (wajib ketik YA)
    if not confirm_strict(stdscr, f"Hapus PERMANEN {len(valid)} item?"):
        return "Hapus dibatalkan"
    ok = 0
    err = []
    for p in valid:
        try:
            if not safe_path(p):
                continue
            if p.is_dir():
                shutil.rmtree(p)
            else:
                p.unlink()
            ok += 1
        except Exception as e:
            err.append(f"{p.name} ({e})")
    selected.clear()
    msg = f"Terhapus permanen: {ok} item"
    if err:
        msg += f"; gagal {len(err)}: {err[0]}"
    return msg


def main(stdscr):
    global mode, cwd, selected, clipboard, clip_root, cut_mode
    global index, top, message, filter_text

    curses.curs_set(0)
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(1, curses.COLOR_CYAN, -1)
    curses.init_pair(2, curses.COLOR_BLACK, curses.COLOR_CYAN)
    curses.init_pair(3, curses.COLOR_YELLOW, -1)
    curses.init_pair(4, curses.COLOR_GREEN, -1)
    curses.init_pair(5, curses.COLOR_MAGENTA, -1)

    while True:
        stdscr.erase()
        h, w = stdscr.getmaxyx()

        if h < 14 or w < 35:
            draw(stdscr, 1, 1, "Perbesar terminal. q = keluar", w - 2)
            stdscr.refresh()
            if stdscr.getch() == ord("q"):
                return
            continue

        if not inside(cwd):
            cwd = root()
            selected.clear()

        files = items()
        index = max(0, min(index, max(0, len(files) - 1)))
        visible = max(1, h - 11)
        top = max(0, min(top, max(0, len(files) - visible)))
        if index < top:
            top = index
        if index >= top + visible:
            top = index - visible + 1

        draw(stdscr, 0, 1, "◆ NEXUS FM", w - 2,
             curses.color_pair(1) | curses.A_BOLD)
        draw(stdscr, 1, 1, f"RUANG: {mode}", 16,
             curses.color_pair(5) | curses.A_BOLD)

        path_text = str(cwd)
        path_width = max(1, w - 20)
        if len(path_text) > path_width:
            path_text = "…" + path_text[-(path_width - 1):]
        draw(stdscr, 1, 18, path_text, w - 20, curses.A_BOLD)
        draw(stdscr, 2, 1, "─" * (w - 2), w - 2, curses.color_pair(1))
        info = f" ISI FOLDER · {len(files)} item"
        if filter_text:
            info += f" · CARI: {filter_text}"
        draw(stdscr, 3, 1, info, w - 2,
             curses.color_pair(1) | curses.A_BOLD)

        for j, p in enumerate(files[top:top + visible]):
            i = top + j
            marked = str(p) in selected

            if p.is_dir():
                icon = "📁"
                size = "<DIR>"
            else:
                icon = "📄"
                try:
                    size = human(p.stat().st_size)
                except OSError:
                    size = "?"

            prefix = "●" if marked else " "
            size_width = min(9, max(5, w // 7))
            name_width = max(1, w - size_width - 9)
            filename = p.name + ("/" if p.is_dir() else "")
            if len(filename) > name_width:
                filename = filename[:max(1, name_width - 1)] + "…"

            name = f"{prefix} {icon} {filename:<{name_width}} {size:>{size_width}}"
            attr = (
                curses.color_pair(2) | curses.A_BOLD if i == index
                else curses.color_pair(1) | curses.A_BOLD if p.is_dir()
                else curses.color_pair(4)
            )
            draw(stdscr, 4 + j, 1, name, w - 2, attr)

        draw(stdscr, h - 7, 1, "─" * (w - 2), w - 2, curses.color_pair(1))
        draw(stdscr, h - 6, 1, f" STATUS: {message}", w - 2,
             curses.color_pair(3) | curses.A_BOLD)
        draw(stdscr, h - 5, 1,
             f" CLIPBOARD: {len(clipboard)} item | "
             f"{'POTONG' if cut_mode else 'SALIN'}",
             w - 2, curses.color_pair(5))
        draw(stdscr, h - 4, 1,
             "▸ NAVIGASI  ↑↓ Pilih | ↵ Buka | Space Tandai | a Semua",
             w - 2, curses.color_pair(1))
        draw(stdscr, h - 3, 1,
             "▸ FILE  c Salin | x Potong | v Tempel | m Pindah | w Nama",
             w - 2, curses.color_pair(1))
        draw(stdscr, h - 2, 1,
             "▸ BUAT  n Folder | f File | / Cari | g Ke | 2 Ruang | e Edit",
             w - 2, curses.color_pair(1))
        draw(stdscr, h - 1, 1,
             "▸ ALAT  d Sampah | D Hapus | r Jalan | t Term | z VIAR | q Keluar",
             w - 2, curses.color_pair(1))
        stdscr.refresh()

        key = stdscr.getch()
        files = items()
        current = files[index] if files and index < len(files) else None
        targets = [Path(s) for s in selected] or (
            [current] if current else []
        )

        try:
            if key == ord("q"):
                break

            elif key == curses.KEY_UP:
                index = max(0, index - 1)

            elif key == curses.KEY_DOWN:
                index = min(max(0, len(files) - 1), index + 1)

            elif key in (curses.KEY_LEFT, curses.KEY_BACKSPACE, 127, 8):
                if selected:
                    selected.clear()
                    message = "Pilihan dibatalkan"
                elif filter_text:
                    filter_text = ""
                    index = top = 0
                    message = "Filter dihapus"
                elif cwd != root():
                    cwd = cwd.parent
                    index = top = 0

            elif key in (10, 13, curses.KEY_ENTER):
                if current and safe_path(current):
                    if current.is_dir():
                        cwd = current
                        index = top = 0
                        filter_text = ""
                        selected.clear()
                    elif current.is_file():
                        external(stdscr, ["nano", str(current)])

            elif key == ord("2"):
                mode = "ANDROID" if mode == "TERMUX" else "TERMUX"
                cwd = root()
                index = top = 0
                filter_text = ""
                selected.clear()
                message = f"Ruang aktif: {mode}"

            elif key == ord("g"):
                value = ask(stdscr, "Folder dalam ruang aktif: ")
                if value:
                    dest = Path(value).expanduser()
                    if not dest.is_absolute():
                        dest = cwd / dest
                    if dest.is_dir() and inside(dest) and not dest.is_symlink():
                        cwd = dest.resolve()
                        index = top = 0
                        filter_text = ""
                        selected.clear()
                        message = "Lokasi dibuka"
                    else:
                        message = "Lokasi tidak valid untuk ruang aktif"

            elif key == ord("/"):
                filter_text = ask(stdscr, "Cari nama (kosong = hapus filter): ")
                index = top = 0
                message = f"Filter: {filter_text}" if filter_text else "Filter dihapus"

            elif key == ord(" "):
                if current:
                    p = str(current)
                    if p in selected:
                        selected.remove(p)
                    else:
                        selected.add(p)

            elif key in (ord("c"), ord("x")):
                valid = [p for p in targets if safe_path(p)]
                if valid:
                    clipboard = valid[:]
                    clip_root = root()
                    cut_mode = key == ord("x")
                    message = f"{len(clipboard)} item disiapkan"
                else:
                    message = "Tidak ada item valid"

            elif key == ord("v"):
                done = 0
                moved = []
                skipped = []
                for src in clipboard[:]:
                    try:
                        # Sumber dicek terhadap ruang ASAL, bukan ruang aktif
                        if not safe_path(src, clip_root) or not src.exists():
                            skipped.append(f"{src.name} (sumber tidak valid)")
                            continue
                        dest = cwd / src.name
                        if not inside(dest) or dest.is_symlink():
                            skipped.append(f"{src.name} (tujuan tidak aman)")
                            continue
                        if src.resolve() == dest.resolve():
                            skipped.append(f"{src.name} (sama)")
                            continue
                        if dest.exists():
                            skipped.append(f"{src.name} (sudah ada)")
                            continue
                        if src.is_dir() and inside(dest, src):
                            skipped.append(f"{src.name} (tujuan di dalam sumber)")
                            continue

                        if cut_mode:
                            # Lintas perangkat: salin dulu, hapus sumber setelah sukses
                            if src.stat().st_dev == cwd.stat().st_dev:
                                shutil.move(str(src), str(dest))
                            elif src.is_dir():
                                shutil.copytree(src, dest, symlinks=True)
                                shutil.rmtree(src)
                            else:
                                shutil.copy2(src, dest)
                                src.unlink()
                            moved.append(src)
                        elif src.is_dir():
                            shutil.copytree(src, dest, symlinks=True)
                        else:
                            shutil.copy2(src, dest)
                        done += 1
                    except Exception as e:
                        skipped.append(f"{src.name} ({e})")

                if cut_mode:
                    clipboard = [p for p in clipboard if p not in moved]
                    if not clipboard:
                        cut_mode = False
                selected.clear()
                message = f"Tempel: {done} berhasil"
                if skipped:
                    message += f"; dilewati {len(skipped)}: {skipped[0]}"

            elif key == ord("e") and current and safe_path(current) and current.is_file():
                external(stdscr, ["nano", str(current)])

            elif key == ord("r") and current and safe_path(current) and current.is_file():
                commands = {
                    ".py": [sys.executable, str(current)],
                    ".sh": ["bash", str(current)],
                    ".bash": ["bash", str(current)],
                    ".js": ["node", str(current)],
                    ".mjs": ["node", str(current)],
                    ".php": ["php", str(current)],
                    ".rb": ["ruby", str(current)],
                }
                cmd = commands.get(current.suffix.lower())
                if cmd:
                    external(stdscr, cmd)
                elif os.access(current, os.X_OK):
                    external(stdscr, [str(current)])
                else:
                    message = "Format tidak dikenali"

            elif key == ord("t"):
                external(stdscr, [
                    os.environ.get("SHELL", "/data/data/com.termux/files/usr/bin/bash")
                ], cwd)

            elif key == ord("n"):
                name = ask(stdscr, "Nama folder baru: ")
                if name and name not in (".", "..") and "/" not in name:
                    (cwd / name).mkdir(exist_ok=False)
                    message = "Folder dibuat"

            elif key == ord("f"):
                name = ask(stdscr, "Nama file baru: ")
                if name and name not in (".", "..") and "/" not in name:
                    (cwd / name).touch(exist_ok=False)
                    message = "File dibuat"

            elif key == ord("w") and current and safe_path(current):
                name = ask(stdscr, f"Nama baru untuk {current.name}: ")
                if name and name not in (".", "..") and "/" not in name:
                    new = cwd / name
                    if new.exists():
                        message = "Nama sudah dipakai"
                    else:
                        current.rename(new)
                        selected.discard(str(current))
                        message = "Nama diganti"

            elif key == ord("d"):
                valid = [p for p in targets if safe_path(p) and p != trash_path()]
                if not valid:
                    message = "Pilih file/folder dulu"
                elif cwd == trash_path():
                    # Di dalam sampah: hapus = permanen
                    message = perm_delete(stdscr, valid)
                elif confirm(stdscr, f"Pindah {len(valid)} item ke sampah?"):
                    message = move_to_trash(valid)
                else:
                    message = "Dibatalkan"

            elif key == ord("D"):
                valid = [p for p in targets if safe_path(p)]
                if not valid:
                    message = "Pilih file/folder dulu"
                else:
                    message = perm_delete(stdscr, valid)

            elif key == ord("m"):
                value = ask(stdscr, "Folder tujuan dalam ruang aktif: ")
                if value:
                    dest = Path(value).expanduser()
                    if not dest.is_absolute():
                        dest = cwd / dest
                    if dest.is_dir() and inside(dest) and not dest.is_symlink():
                        valid = [p for p in targets if safe_path(p)]
                        if valid and confirm(stdscr, f"Pindah {len(valid)} item ke sini?"):
                            ok = 0
                            skipped = []
                            for src in valid:
                                try:
                                    target = dest / src.name
                                    if target.exists() or not inside(target):
                                        skipped.append(f"{src.name} (bentrok)")
                                        continue
                                    if src.resolve() == target.resolve():
                                        skipped.append(f"{src.name} (sama)")
                                        continue
                                    if src.is_dir() and inside(target, src):
                                        skipped.append(f"{src.name} (di dalam sumber)")
                                        continue
                                    shutil.move(str(src), str(target))
                                    ok += 1
                                except Exception as e:
                                    skipped.append(f"{src.name} ({e})")
                            selected.clear()
                            message = f"Pindah: {ok} berhasil"
                            if skipped:
                                message += f"; dilewati {len(skipped)}: {skipped[0]}"
                    else:
                        message = "Folder tujuan tidak valid"

            elif key == ord("z"):
                launcher = Path.home() / "bin" / "viar"
                if launcher.is_file():
                    external(stdscr, [str(launcher)])
                    message = "Kembali dari VIAR"
                else:
                    message = "Launcher VIAR tidak ditemukan"

            elif key == ord("a"):
                selected = {str(p) for p in files}
                message = f"{len(selected)} item dipilih"

        except Exception as e:
            message = f"Error: {e}"


if __name__ == "__main__":
    curses.wrapper(main)
