import sys, subprocess, json, numpy as np
from faster_whisper import WhisperModel
a = np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',sys.argv[1],'-f','s16le','-ac','1','-ar','16000','-'],capture_output=True).stdout, np.int16).astype(np.float32)/32768
m = WhisperModel(sys.argv[2] if len(sys.argv)>2 else 'base.en', device='cpu', compute_type='int8')
segs,_ = m.transcribe(a, word_timestamps=True)
W=[]
for s in segs:
    print(f'{s.start:6.2f} {s.text}')
    W += [[round(w.start,2),round(w.end,2),w.word.strip()] for w in s.words]
json.dump(W, open(sys.argv[1]+'.words.json','w'))
