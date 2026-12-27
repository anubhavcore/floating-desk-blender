#!/usr/bin/env python3
"""One command for every step. Needs Blender 5.3+, FFmpeg and `pip install -r requirements.txt`.

  python make.py check        movement test, renders nothing (about 10 s)
  python make.py blend        save floating_desk.blend so you can open the animated scene in Blender
  python make.py preview      grey mesh preview video, to judge movement before spending render time
  python make.py still        one finished picture
  python make.py frames       final-quality frames (stops and resumes safely)
  python make.py video        glow, colour grade and MP4 from those frames (no new render)
  python make.py comparison   vertical split-screen: final on top, mesh below, with wireframe/clay reveals
  python make.py sound        soft sound design for whichever of those two videos exist

Options: --frames 1-120  --res 1920  --samples 64  --blender /path/to/blender
Everything renders one process at a time on purpose: two at once made our laptop ten times slower."""
import argparse, glob, os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.abspath(__file__)); SC = os.path.join(ROOT, 'scripts'); RN = os.path.join(ROOT, 'renders')

def find_blender(given):
    guess = [given, os.environ.get('BLENDER'), shutil.which('blender'), '/Applications/Blender.app/Contents/MacOS/Blender'] + sorted(glob.glob('C:/Program Files/Blender Foundation/Blender 5*/blender.exe'), reverse=True)
    for p in guess:
        if p and os.path.exists(p): return p
    sys.exit('Blender not found. Pass --blender /path/to/blender or set the BLENDER environment variable.')
def py(*a, **env): subprocess.run([sys.executable, *a], cwd=SC, check=True, env={**os.environ, **env})
def shoot(a, *args, **env):
    for sky in ('sky_plate', 'sky_wide'):
        if not os.path.exists(os.path.join(ROOT, 'assets', sky+'.png')): py(sky.replace('_plate', '')+'.py')
    cmd = [find_blender(a.blender), '-b', '--factory-startup', '--python-exit-code', '1', '--python', os.path.join(SC, 'shoot.py'), '--', *map(str, args)]
    p = subprocess.Popen(cmd, env={**os.environ, **env}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace'); keep = []
    for line in p.stdout:
        keep.append(line)
        if line.startswith(('built', 'RENDERED', 'DEVICE', 'OVERLAPS', '   (', '  f', 'END', 'blades')) or 'Saved' in line: print(line.rstrip())
    if p.wait(): sys.exit(''.join(keep[-25:]))
def label_font(a):
    d = os.path.dirname(find_blender(a.blender)); hits = [p for b in (d, os.path.join(d, '..', 'Resources')) for p in glob.glob(os.path.join(b, '5.*', 'datafiles', 'fonts', 'Inter.woff2'))]
    return hits[0] if hits else os.environ.get('LABEL_FONT') or sys.exit('Set LABEL_FONT to any .ttf file.')
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('step', choices=['check', 'blend', 'preview', 'still', 'frames', 'video', 'comparison', 'sound'])
    ap.add_argument('--frames', default='1-120'); ap.add_argument('--res', type=int, default=1920); ap.add_argument('--samples', type=int, default=64); ap.add_argument('--blender'); a = ap.parse_args(); d = lambda *p: os.path.join(RN, *p); os.makedirs(RN, exist_ok=True)
    if a.step == 'check': shoot(a, '--anim', '--density', 0, '--check')
    if a.step == 'blend': shoot(a, '--anim', '--no-render', '--save', os.path.join(ROOT, 'floating_desk.blend')); print('saved floating_desk.blend')
    if a.step == 'preview':
        shoot(a, '--anim', '--density', .15, '--res', 960, '--samples', 10, '--frames', a.frames, '--outdir', d('preview'), CLAY='1'); py('post_anim.py', d('preview'), d('preview_png'), d('preview.mp4'), '--look', 'plain')
    if a.step == 'still': shoot(a, '--res', a.res, '--samples', a.samples, '--out', d('still.exr')); [py('post.py', d('still.npy'), d(f'still_{k}.png'), '--look', k) for k in ('glow', 'natural')]
    if a.step == 'frames': shoot(a, '--anim', '--res', a.res, '--samples', a.samples, '--frames', a.frames, '--outdir', d('final'))
    if a.step == 'video': py('post_anim.py', d('final'), d('final_png'), d('floating_desk.mp4'), '--look', 'glow')
    if a.step == 'comparison':
        if len(glob.glob(d('final_png', 'f_*.png'))) < 120: sys.exit('Run "frames" and "video" first: the comparison needs all 120 finished frames.')
        c = d('compare'); shoot(a, '--anim', '--density', .15, '--res', 1920, '--samples', 12, '--style', 'wire', '--frames', '1-55', '--outdir', c+'/wire'); shoot(a, '--anim', '--res', 1920, '--samples', 16, '--style', 'flat', '--frames', '61-99', '--outdir', c+'/flat')
        shoot(a, '--anim', '--res', 1920, '--samples', 12, '--frames', '39-77', '--outdir', c+'/clay', CLAY='1'); shoot(a, '--anim', '--density', .15, '--res', 1920, '--samples', 12, '--outdir', c+'/mesh', CLAY='1')
        f = label_font(a); py('compare_cut.py', 'crops', LABEL_FONT=f); py('compare_cut.py', 'video', d('comparison.mp4'), LABEL_FONT=f)
    if a.step == 'sound':
        todo = [k for k, f in (('final', 'floating_desk.mp4'), ('comparison', 'comparison.mp4')) if os.path.exists(d(f))]
        if not todo: sys.exit('Run "video" or "comparison" first: there is nothing to add sound to yet.')
        for k in todo: py('sound_mix.py', k)
if __name__ == '__main__': main()
