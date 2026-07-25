#!/usr/bin/env python3
"""
酷狗 KRC → LRC 歌词转换工具

支持三种使用模式：
  1. 交互菜单模式      python krc2lrc.py
  2. 命令行单文件转换   python krc2lrc.py song.krc
  3. 命令行批量转换     python krc2lrc.py -b ./krc_dir -o ./lrc_dir
  4. 拖拽文件到脚本     直接转换拖入的 KRC 文件

KRC 格式: [timestamp, duration]<0,0,0>lyric<0,0,0>text
LRC 格式: [mm:ss.xx]lyric text
"""

import zlib
import re
import os
import sys
import argparse
from pathlib import Path

# 修复 Windows 终端 GBK 编码下 print 特殊字符报错问题
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ═══════════════════════════════════════════════════
#  核心解码函数（保持不变）
# ═══════════════════════════════════════════════════

ENCRYPT_KEY = (64, 71, 97, 119, 94, 50, 116, 71, 81, 54, 49, 45, 206, 210, 110, 105)


def krc_decode(content: bytes) -> str:
    """解密 KRC 二进制内容，返回明文文本"""
    content = content[4:]  # 跳过前 4 字节头部
    compress_content = bytes(
        content[i] ^ ENCRYPT_KEY[i % len(ENCRYPT_KEY)] for i in range(len(content))
    )
    text_bytes = zlib.decompress(compress_content)
    return text_bytes.decode("utf-8")


def krc2lrc(text: str) -> str:
    """
    将 KRC 格式文本转为标准 LRC 格式
    KRC 示例: [108,90]<0,0,0>作<0,17,0>词：<17,0,0>黄<17,47,0>俊<64,26,0>郎
    LRC 示例: [00:00.10]作词：黄俊郎
    """
    output = []
    for line in text.split("\n"):
        output.append(parse_line(line))
    return "\n\n".join(output)


def parse_line(line: str) -> str:
    """解析单行 KRC 歌词"""
    ts_re = r"^\[(\d+),(\d+)\]"
    ts_re2 = r"<\d+,\d+,\d+>"
    m = re.match(ts_re, line)
    if m:
        ts = ts2str(int(m.group(1)))
        lyrics = re.sub(ts_re, "", line)
        lyrics = re.sub(ts_re2, "", lyrics)
        return f"[{ts}]{lyrics}"
    return line


def ts2str(ts: int) -> str:
    """将 KRC 时间戳（毫秒）转为 LRC 时间格式 mm:ss.xx"""
    minutes = ts // 60000
    seconds = (ts - minutes * 60000) / 1000
    return f"{minutes:02d}:{seconds:.2f}"


# ═══════════════════════════════════════════════════
#  辅助函数
# ═══════════════════════════════════════════════════

def extract_song_name(filename: str) -> str:
    """
    从 KRC 文件名提取 "歌手 - 歌名"
    文件名格式: Artist - SongTitle-32位哈希-时间戳-序号.krc
    示例: 音阙诗听、泠鸢yousa - 还是你的笑容最可爱-c04fc...→ 音阙诗听、泠鸢yousa - 还是你的笑容最可爱
    """
    basename = filename.replace(".krc", "").replace(".KRC", "")
    # 匹配 32-char 十六进制哈希，它标识了歌名和元数据的分界
    hash_pattern = r"-[0-9a-fA-F]{32}-"
    m = re.search(hash_pattern, basename)
    if m:
        return basename[:m.start()]
    # 兜底：如果没找到哈希，返回完整 basename
    return basename


def find_krc_files(directory: str, recursive: bool = False) -> list:
    """扫描目录下所有 .krc 文件，按文件名排序"""
    path = Path(directory)
    if recursive:
        files = sorted(path.rglob("*.krc"))
    else:
        files = sorted(path.glob("*.krc"))
    return files


# ═══════════════════════════════════════════════════
#  转换逻辑
# ═══════════════════════════════════════════════════

def convert_file(krc_path: str, output_dir: str | None = None,
                 keep_decode: bool = False) -> bool:
    """
    转换单个 KRC 文件 → LRC 文件
    返回 True 表示成功，False 表示失败
    """
    krc_file = Path(krc_path)

    if not krc_file.exists():
        print(f"  ✗ 文件不存在: {krc_path}")
        return False
    if krc_file.suffix.lower() != ".krc":
        print(f"  ✗ 不是 KRC 文件: {krc_file.name}")
        return False

    try:
        # 读取并解密
        with open(krc_file, "rb") as f:
            raw = f.read()

        decoded = krc_decode(raw)
        lrc = krc2lrc(decoded)

        # 确定输出路径
        if output_dir:
            out_dir = Path(output_dir)
        else:
            out_dir = krc_file.parent
        out_dir.mkdir(parents=True, exist_ok=True)

        song_name = extract_song_name(krc_file.name)
        out_path = _unique_path(out_dir / f"{song_name}.lrc")

        # 写入 LRC 文件
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(lrc)

        # 可选：保留中间解码文件
        if keep_decode:
            decode_path = out_dir / f"{song_name}_decode.txt"
            with open(decode_path, "w", encoding="utf-8") as f:
                f.write(decoded)

        print(f"  ✓ {krc_file.name} → {out_path.name}")
        return True

    except zlib.error:
        print(f"  ✗ {krc_file.name}: 解密失败，文件可能已损坏或不是 KRC 格式")
        return False
    except Exception as e:
        print(f"  ✗ {krc_file.name}: {e}")
        return False


def _unique_path(path: Path) -> Path:
    """如果路径已存在，自动追加序号 (1), (2)... 避免覆盖"""
    if not path.exists():
        return path
    stem, ext = path.stem, path.suffix
    parent = path.parent
    counter = 1
    while True:
        new_path = parent / f"{stem} ({counter}){ext}"
        if not new_path.exists():
            return new_path
        counter += 1


def batch_convert(input_dir: str, output_dir: str | None = None,
                  recursive: bool = False, keep_decode: bool = False) -> tuple[int, int]:
    """
    批量转换目录下所有 KRC 文件
    返回 (成功数, 失败数)
    """
    krc_files = find_krc_files(input_dir, recursive)
    if not krc_files:
        print(f"在 '{input_dir}' 中没有找到 .krc 文件")
        return 0, 0

    print(f"\n找到 {len(krc_files)} 个 KRC 文件\n")
    success, fail = 0, 0

    for i, krc_file in enumerate(krc_files, 1):
        print(f"[{i}/{len(krc_files)}]", end=" ")
        if convert_file(str(krc_file), output_dir, keep_decode):
            success += 1
        else:
            fail += 1

    print(f"\n{'─' * 40}")
    print(f"转换完成: 成功 {success} 个, 失败 {fail} 个")
    return success, fail


# ═══════════════════════════════════════════════════
#  交互式菜单
# ═══════════════════════════════════════════════════

def print_banner():
    print("\n" + "=" * 46)
    print("    酷狗 KRC → LRC 歌词转换工具")
    print("=" * 46)


def interactive_menu():
    """交互式菜单模式"""
    print_banner()
    print("[1] 转换单个 KRC 文件")
    print("[2] 批量转换当前目录下所有 KRC 文件")
    print("[3] 批量转换指定目录下所有 KRC 文件")
    print("[4] 查看帮助")
    print("[0] 退出")
    print("=" * 46)

    while True:
        try:
            choice = input("\n请选择 [0-4]: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break

        if choice == "0":
            print("再见！")
            break
        elif choice == "1":
            _menu_single()
        elif choice == "2":
            _menu_batch_current()
        elif choice == "3":
            _menu_batch_custom()
        elif choice == "4":
            _menu_help()
        else:
            print("无效选择，请输入 0-4")


def _menu_single():
    while True:
        path = input("请输入 KRC 文件路径（输入 q 返回）: ").strip().strip('"')
        if path.lower() == "q":
            return
        if not path:
            continue

        keep = input("保留中间解码文件？(y/N): ").strip().lower() == "y"
        convert_file(path, keep_decode=keep)

        again = input("\n继续转换下一个？(y/N): ").strip().lower()
        if again != "y":
            return


def _menu_batch_current():
    files = find_krc_files(".", recursive=False)
    if not files:
        print("当前目录下没有找到 .krc 文件")
        return

    print(f"\n找到 {len(files)} 个 KRC 文件")
    confirm = input("是否开始转换？(Y/n): ").strip().lower()
    if confirm in ("", "y"):
        batch_convert(".", output_dir="lrc_output")


def _menu_batch_custom():
    path = input("请输入目录路径（输入 q 返回）: ").strip().strip('"')
    if path.lower() == "q":
        return
    if not os.path.isdir(path):
        print(f"目录不存在: {path}")
        return

    recursive = input("递归子目录？(y/N): ").strip().lower() == "y"

    files = find_krc_files(path, recursive=recursive)
    if not files:
        print(f"在 '{path}' 中没有找到 .krc 文件")
        return

    print(f"\n找到 {len(files)} 个 KRC 文件")
    confirm = input("是否开始转换？(Y/n): ").strip().lower()
    if confirm in ("", "y"):
        batch_convert(path, output_dir="lrc_output", recursive=recursive)


def _menu_help():
    print("""
使用方法:
  · 无参数运行         → 进入交互菜单
  · python krc2lrc.py song.krc          → 转换单个文件
  · python krc2lrc.py file1.krc file2.krc → 转换多个文件
  · python krc2lrc.py -b ./dir          → 批量转换目录
  · python krc2lrc.py -b ./dir -r       → 递归扫描子目录
  · python krc2lrc.py -o ./out song.krc → 指定输出目录
  · 拖拽 .krc 文件到脚本上              → 直接转换

选项:
  -o, --output DIR    指定 LRC 输出目录（默认与源文件同目录）
  -b, --batch DIR     批量扫描并转换指定目录
  -r, --recursive     递归扫描子目录（配合 -b 使用）
  --keep-decode       保留中间解码文本文件
""")


# ═══════════════════════════════════════════════════
#  命令行入口
# ═══════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        description="酷狗 KRC → LRC 歌词转换工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python krc2lrc.py song.krc             单文件转换
  python krc2lrc.py a.krc b.krc          多文件转换
  python krc2lrc.py -b ./music           批量转换 ./music 目录
  python krc2lrc.py -b . -r              递归转换当前目录及子目录
  python krc2lrc.py -o ./lrc song.krc    指定输出目录
        """,
    )
    parser.add_argument("files", nargs="*", help="一个或多个 KRC 文件路径")
    parser.add_argument("-o", "--output", help="LRC 输出目录（默认与源文件同目录）")
    parser.add_argument("-b", "--batch", help="批量模式：扫描指定目录下所有 .krc 文件")
    parser.add_argument("-r", "--recursive", action="store_true", help="递归扫描子目录（配合 -b 使用）")
    parser.add_argument("--keep-decode", action="store_true", help="保留中间解码文本文件")

    args = parser.parse_args()

    # 批量模式
    if args.batch:
        batch_convert(args.batch, args.output, args.recursive, args.keep_decode)
        return

    # 单/多文件模式
    if args.files:
        success, fail = 0, 0
        for f in args.files:
            if convert_file(f, args.output, args.keep_decode):
                success += 1
            else:
                fail += 1
        if len(args.files) > 1:
            print(f"\n转换完成: 成功 {success} 个, 失败 {fail} 个")
        return

    # 无参数 → 交互菜单
    interactive_menu()


if __name__ == "__main__":
    main()
