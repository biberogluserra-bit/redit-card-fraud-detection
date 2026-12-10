from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'.runtime'))
from deney_yenile import FoldModel,prepare_features,metrics,CAT
import pandas as pd,numpy as np,joblib
S=ROOT/'sonuclar'
sys.modules['__main__'].FoldModel=FoldModel
d=pd.read_csv(ROOT/'semaglutide_FAERS_cleaned.csv');x=prepare_features(d)
sp=pd.read_csv(S/'veri_bolmesi.csv');train=set(sp.loc[sp.split=='train','row']);test=set(sp.loc[sp.split=='test','row'])
assert not train&test and len(train|test)==len(d)
pr=pd.read_csv(S/'tum_test_tahminleri.csv');assert set(pr.row)==test
assert np.array_equal(pr.y.to_numpy(),d.iloc[pr.row].serious.map({1:1,2:0}).to_numpy())
met=pd.read_csv(S/'metrikler.csv');verified=[]
for n in ['Logistic Regression','XGBoost','LightGBM','CatBoost','MLP']:
 seen=[]
 for k in range(1,6):
  a=pd.read_csv(S/f'outer{k}_{n.replace(" ","_")}_tahmin.csv');seen.extend(a.row)
 assert len(seen)==len(set(seen))==len(train) and set(seen)==train
 m=joblib.load(S/f'{n.replace(" ","_")}.joblib');p=m.predict_proba(x.iloc[pr.row])[:,1];assert np.allclose(p,pr[n],atol=1e-10)
 for col,vals in m.vocab.items():assert set(vals)==set(x.loc[list(train),col])
 expected=met[(met.model==n)&(met.evaluation=='random_050')].iloc[0];actual=metrics(pr.y,p)
 for key,val in actual.items():assert np.isclose(expected[key],val,atol=1e-10), (n,key)
 verified.append(n)
assert len(pd.read_csv(S/'eslestirilmis_karsilastirma.csv'))==10
(S/'bagimsiz_dosya_kontrolu.json').write_text(json.dumps({'models_verified':verified,'outer_validation_rows_cover_training_once_per_model':True,'train_test_disjoint':True,'stored_predictions_match_reloaded_models':True,'metrics_match_predictions':True,'category_vocabularies_train_only':True},indent=2),encoding='utf-8')
print('All saved predictions, splits, vocabularies and metrics verified')
