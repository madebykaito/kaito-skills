#!/usr/bin/env python3
"""Summarize writing patterns from sent mail without saving messages.

With --owner, the profile goes to that owner's voice.md (a brand's voice). Without it, the patterns are the user's
own and go into the voice pillar (handoff/voice.md in the memory folder) as one inferred line, through
kaito-mem.sh pillars set.
"""
import argparse
import collections
import mailbox
import os
import re
import subprocess
import sys
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('export', help='mbox file or Maildir directory containing sent mail')
p.add_argument('--owner', help='business owner id; leave out for the user\'s own voice')
a = p.parse_args()
K = Path(os.environ.get('KAITO_HOME', Path.home() / '.kaito'))
root = None
if a.owner is not None:
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', a.owner) or len(a.owner) > 64:
        p.error('invalid owner id')
    root = K / 'owners' / a.owner
    if not (root / 'owner.json').is_file():
        p.error('owner not found')
source = Path(a.export)
if not source.exists():
    p.error('mail export not found')
box = mailbox.Maildir(source, create=False) if source.is_dir() else mailbox.mbox(source, create=False)
lengths, sentences = [], []
for msg in box:
    parts = msg.walk() if msg.is_multipart() else [msg]
    for part in parts:
        if part.get_content_type() != 'text/plain' or part.get_content_disposition() == 'attachment':
            continue
        raw = part.get_payload(decode=True)
        if raw is None:
            continue
        text = raw.decode(part.get_content_charset() or 'utf-8', errors='replace')
        text = re.split(r'(?m)^(?:On .+ wrote:|>+|-- $)', text)[0]
        words = re.findall(r'\b\w+\b', text, flags=re.UNICODE)
        if words:
            lengths.append(len(words))
            sentences.extend(len(re.findall(r'\b\w+\b', s)) for s in re.split(r'[.!?]+', text) if re.search(r'\w', s))
        break
box.close()
if not lengths:
    p.error('no plain-text messages found')
avg_msg = round(sum(lengths) / len(lengths))
avg_sentence = round(sum(sentences) / len(sentences))
common = collections.Counter('short (under 50 words)' if n < 50 else 'medium (50 to 149 words)' if n < 150 else 'long (150 or more words)' for n in lengths).most_common(1)[0][0]

if root is None:
    # The user's own voice: one line in the voice pillar, marked inferred until the user confirms it.
    here = Path(__file__).resolve().parent
    mem = here.parent.parent / 'helpmekaito' / 'scripts' / 'kaito-mem.sh'
    if not mem.is_file():
        mem = K / 'store' / 'helpmekaito' / 'scripts' / 'kaito-mem.sh'
    if not mem.is_file():
        sys.exit('kaito-voice: kaito-mem.sh not found; run ./setup in kaito-skills')
    label = '**Email.**'
    line = f'{label} From {len(lengths)} sent messages: about {avg_msg} words a message and {avg_sentence} words a sentence; most messages are {common}.'
    def mem_run(*args):
        return subprocess.run(['sh', str(mem), *args], cwd=str(K) if K.is_dir() else '/', capture_output=True, text=True)
    d = mem_run('dir')
    pillar = Path(d.stdout.strip()) / 'handoff' / 'voice.md'
    if not pillar.is_file():
        mem_run('pillars', 'init')
    args = ['pillars', 'set', 'voice', 'By channel', line, '--inferred']
    try:
        if any(x.startswith(label) for x in pillar.read_text(encoding='utf-8').splitlines()):
            args += ['--replace', label]
    except OSError:
        pass
    r = mem_run(*args)
    if r.returncode != 0:
        why = (r.stderr or r.stdout).strip().splitlines()
        sys.exit('kaito-voice: could not write the voice pillar' + (f': {why[-1]}' if why else ''))
    print(f'voice={pillar}\nmessages={len(lengths)}')
    sys.exit(0)

profile = f'# Voice profile\n\nBased on {len(lengths)} sent messages. Review before use; counts are only a starting point.\n\n- Average message length: {avg_msg} words.\n- Average sentence length: {avg_sentence} words.\n- Common message length: {common}.\n'
out = root / 'voice.md'
if out.exists():
    p.error('voice.md already exists; move or review it before generating a replacement')
fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, 'w', encoding='utf-8') as f:
    f.write(profile)
print(f'voice={out}\nmessages={len(lengths)}')
