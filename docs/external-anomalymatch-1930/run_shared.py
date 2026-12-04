"""Invoke the pinned, unmodified ESA training and inference entry points."""
import csv,json,os,sys
from pathlib import Path
import torch
import anomaly_match as am
from anomaly_match.prediction import AnomalyScoreDB,prediction_db_path
from anomaly_match_ui import BackendInterface
p=Path.cwd()
name=sys.argv[1]
torch.set_num_threads(1)
cfg=am.get_default_cfg()
cfg.name=name
cfg.output_dir=str(p/'runs')
cfg.data_dir=str(p/'../external-1730/train')
cfg.prediction_search_dir=str(p/os.environ.get('AM_TEST','test'))
cfg.label_file=str(p/'labels.csv')
cfg.num_train_iter=int(os.environ.get('AM_STEPS','24'))
cfg.batch_size=4
cfg.uratio=2
cfg.num_workers=0
cfg.eval_batch_size=16
cfg.N_batch_prediction=16
cfg.normalisation.image_size=[224,224]
cfg.seed=26948
cfg.pretrained=True
cfg.log_level='INFO'
print('versions',torch.__version__,am.__file__,'CUDA',torch.cuda.is_available(),flush=True)
if len(sys.argv)>2: cfg.model_path=str(Path(sys.argv[2]).resolve())
session=am.Session(cfg)
if len(sys.argv)==2:
 BackendInterface.set_session(session)
 proc,tempdir,progress=BackendInterface.launch_training_subprocess()
 for line in proc.stderr: sys.stdout.write(line.decode(errors="replace"));sys.stdout.flush()
 rc=proc.wait()
 print('TRAIN_RETURN',rc,'MODEL',session.cfg.model_path,'OUTPUT',session.cfg.output_dir,flush=True)
 if rc or not Path(session.cfg.model_path).is_file(): raise SystemExit(rc or 91)
if os.environ.get('AM_TRAIN_ONLY')=='1':
 Path('trained-250-path.txt').write_text(str(Path(session.cfg.model_path).resolve())+'\n')
 raise SystemExit(0)
session.evaluate_all_images()
session.save_session()
with AnomalyScoreDB(prediction_db_path(session.cfg),read_only=True) as db:
 n=db.get_count(); rows=db.get_top_results(n)
 print('SCORED_ROWS',n,flush=True)
 Path(f'{name}-scores.json').write_text(json.dumps(rows,indent=2,default=str)+'\n')
 for i,r in enumerate(rows,1):
  if 'PEARLS' in r['filename'] or 'DIMA' in r['filename'] or i<=12: print('RANK',i,r['filename'],r['score'],flush=True)
