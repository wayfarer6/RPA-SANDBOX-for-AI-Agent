"""Make a captioned MP4 from real Multi-View video and an explicit edit list.

Usage: python edit_demo_video.py raw.webm storyboard.json output.mp4
Storyboard: [{"start": 0, "end": 10, "speed": 1, "caption": "English explanation"}]
Requires ffmpeg on PATH or the optional imageio-ffmpeg package.
Each segment is cut from the supplied recording. Optional still/duration entries
show original evidence screenshots; label these clearly in the caption.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import textwrap


def stamp(seconds):
    ms = round(seconds * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('storyboard', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--language', choices=['en', 'ko'], default='en')
    parser.add_argument('--compact-captions', action='store_true',
                        help='Use a smaller bottom caption band for unobstructed bank views.')
    args = parser.parse_args()
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    segments = json.loads(args.storyboard.read_text())
    captions = []
    cursor = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='bank-video-') as tmp:
        root = Path(tmp)
        clips = []
        for i, segment in enumerate(segments):
            start = float(segment.get('start', 0))
            end = float(segment['duration']) if 'still' in segment else float(segment['end'])
            speed = float(segment.get('speed', 1))
            if start < 0 or end <= start or speed <= 0:
                raise ValueError('Invalid source range or playback speed')
            label = str(segment['caption'])
            if speed != 1:
                label += f' [{speed:g}배속]' if args.language == 'ko' else f' [{speed:g}x playback]'
            width = (132 if args.language == 'en' else 68) if args.compact_captions else (100 if args.language == 'en' else 52)
            lines = '\n'.join(textwrap.wrap(label, width=width,
                                              break_long_words=False, break_on_hyphens=False))
            caption = root / f'{i}.txt'
            caption.write_text(lines)
            clip = root / f'{i}.mp4'
            band, size, offset, spacing = (78,22,64,6) if args.compact_captions else (118,29,97,10)
            filters = (f'setpts=(PTS-STARTPTS)/{speed},fps=20,'
                       f'drawbox=x=0:y=ih-{band}:w=iw:h={band}:color=black@0.85:t=fill,'
                       f'drawtext=font=Noto Sans CJK KR:textfile={caption}:expansion=none:fontsize={size}:fontcolor=white:x=40:y=h-{offset}:line_spacing={spacing}')
            source_args = (['-loop','1','-t',str(end),'-i',str(args.storyboard.parent / segment['still'])]
                           if 'still' in segment else ['-ss',str(start),'-t',str(end-start),'-i',str(args.source)])
            subprocess.run([ffmpeg,'-hide_banner','-loglevel','error','-y',*source_args,
                            '-vf',filters,'-an','-c:v','libx264','-preset','fast',
                            '-crf','24','-pix_fmt','yuv420p',str(clip)],check=True)
            duration = (end-start)/speed
            captions.append(f'{i+1}\n{stamp(cursor)} --> {stamp(cursor+duration)}\n{lines}\n')
            cursor += duration
            clips.append(clip)
        concat = root / 'clips.txt'
        concat.write_text(''.join(f"file '{p}'\n" for p in clips))
        subprocess.run([ffmpeg,'-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(concat),
                        '-c','copy','-movflags','+faststart',str(args.output)],check=True)
    args.output.with_suffix('.srt').write_text('\n'.join(captions))
    print(f'Wrote {args.output}: {cursor:.1f} seconds, {len(segments)} source segments')


if __name__ == '__main__':
    main()
