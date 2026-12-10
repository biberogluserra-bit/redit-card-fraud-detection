"""Reproducible nested model comparison. Run python deney_yenile.py --data CSV --out sonuclar."""
from pathlib import Path
import os, sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'.runtime'))
os.environ.setdefault('OMP_NUM_THREADS','4')
os.environ.setdefault('OPENBLAS_NUM_THREADS','4')
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'.plot_cache'))
import argparse,json,time,hashlib,platform,warnings,itertools
import numpy as np,pandas as pd,joblib,sklearn,catboost,xgboost,lightgbm
from catboost import CatBoostClassifier,Pool
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
from sklearn.model_selection import train_test_split,StratifiedKFold
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder,StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import roc_auc_score,f1_score,roc_curve,confusion_matrix
from sklearn.inspection import permutation_importance
from scipy.stats import binomtest
from threadpoolctl import threadpool_limits
from analiz import prepare_features,CAT,metrics
RS=42
NAMES=['Logistic Regression','XGBoost','LightGBM','CatBoost','MLP']
GRID={'Logistic Regression':[{'C':.5},{'C':1.0}],
      'XGBoost':[{'max_depth':4},{'max_depth':6}],
      'LightGBM':[{'num_leaves':15},{'num_leaves':31}],
      'CatBoost':[{'depth':4},{'depth':6}],
      'MLP':[{'alpha':.001},{'alpha':.01}]}

def log(*a):print(*a,flush=True)
def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2,default=lambda x:x.item() if hasattr(x,'item') else str(x)),encoding='utf-8')

class FoldModel:
    """Category vocabularies learned on this fit's training rows only."""
    def __init__(self,name,params):self.name=name;self.params=params
    def encode(self,X):
        q=X.copy()
        for c,values in self.vocab.items():q[c]=pd.Categorical(q[c],categories=values)
        if self.name=='XGBoost':
            for c in self.vocab:q[c]=q[c].cat.codes.astype(float).replace(-1,np.nan)
            return q.to_numpy(dtype=float)
        return q
    def fit(self,X,y):
        cats=[c for c in CAT if c in X];nums=[c for c in X if c not in cats]
        self.vocab={c:sorted(X[c].unique().tolist()) for c in cats} if self.name in ['XGBoost','LightGBM'] else {}
        p=self.params
        if self.name=='CatBoost':
            self.model=CatBoostClassifier(iterations=600,learning_rate=.05,**p,random_seed=RS,thread_count=4,verbose=False,allow_writing_files=False)
            self.model.fit(X,y,cat_features=cats)
        elif self.name in ['XGBoost','LightGBM']:
            common=dict(n_estimators=600,learning_rate=.05,subsample=.8,colsample_bytree=.8,n_jobs=4,random_state=RS,**p)
            self.model=XGBClassifier(**common,tree_method='hist',enable_categorical=True,feature_types=['c' if c in cats else 'q' for c in X],eval_metric='auc') if self.name=='XGBoost' else LGBMClassifier(**common,subsample_freq=1,verbosity=-1)
            self.model.fit(self.encode(X),y.to_numpy())
        else:
            pre=ColumnTransformer([('num',make_pipeline(SimpleImputer(strategy='median'),StandardScaler()),nums),('cat',OneHotEncoder(handle_unknown='ignore',min_frequency=20),cats)])
            est=LogisticRegression(**p,max_iter=2000,random_state=RS) if self.name=='Logistic Regression' else MLPClassifier(**p,hidden_layer_sizes=(64,32),max_iter=150,early_stopping=False,random_state=RS)
            self.model=make_pipeline(pre,est)
            self.model.fit(X,y)
        return self
    def predict_proba(self,X):return self.model.predict_proba(self.encode(X) if self.vocab else X)

def tune(name,X,y,tag,out):
    folds=list(StratifiedKFold(3,shuffle=True,random_state=RS).split(X,y));rows=[];pred=[]
    for j,p in enumerate(GRID[name]):
        oof=np.zeros(len(y));auc=[]
        for k,(tr,va) in enumerate(folds):
            m=FoldModel(name,p).fit(X.iloc[tr],y.iloc[tr]);v=m.predict_proba(X.iloc[va])[:,1];oof[va]=v;auc.append(roc_auc_score(y.iloc[va],v))
        rows.append({'candidate':j,'params':p,'inner_auc':float(np.mean(auc)),'fold_auc':auc});pred.append(oof)
    best=int(np.argmax([r['inner_auc'] for r in rows]));p=GRID[name][best]
    thresholds=np.round(np.arange(.1,.901,.01),2);th=float(thresholds[np.argmax([f1_score(y,pred[best]>=t) for t in thresholds])])
    dump(out/f'{tag}_{name.replace(" ","_")}_ayar.json',{'trials':rows,'selected':p,'threshold':th})
    return p,th

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data',default=str(ROOT/'semaglutide_FAERS_cleaned.csv'));ap.add_argument('--out',default=str(ROOT/'sonuclar'));a=ap.parse_args()
    out=Path(a.out);out.mkdir(exist_ok=True,parents=True)
    d=pd.read_csv(a.data);X=prepare_features(d);y=d.serious.map({1:1,2:0});dates=pd.to_datetime(d.receive_date)
    assert len(d)==82026 and d.report_id.is_unique and y.notna().all()
    tr,te=train_test_split(np.arange(len(d)),test_size=.2,stratify=y,random_state=RS)
    groupcols=['age_years','sex','country','drug_name','indication','route','receive_date'];groups=pd.util.hash_pandas_object(d[groupcols],index=False)
    dump(out/'veri_denetimi.json',{'n':len(d),'sha256':hashlib.sha256(Path(a.data).read_bytes()).hexdigest(),'classes':y.value_counts().to_dict(),'missing_raw':d.isna().sum().to_dict(),'date_min':str(dates.min()),'date_max':str(dates.max()),'shared_predictor_date_groups':len(set(groups.iloc[tr])&set(groups.iloc[te])),'versions':{k:v.__version__ for k,v in [('numpy',np),('pandas',pd),('sklearn',sklearn),('catboost',catboost),('xgboost',xgboost),('lightgbm',lightgbm)]},'python':platform.python_version(),'protocol':'5 outer x 3 inner stratified folds; two candidates per model; fold-specific preprocessing; fixed 600 boosting rounds; MLP 64/32 max150 no early stopping; seed42; threads4; historical holdout reused'} )
    split=pd.DataFrame({'row':np.arange(len(d)),'report_id':d.report_id,'split':'test'});split.loc[tr,'split']='train';split.to_csv(out/'veri_bolmesi.csv',index=False)
    cv=[];outer=list(StratifiedKFold(5,shuffle=True,random_state=RS).split(tr,y.iloc[tr]))
    for name in NAMES:
        for k,(it,iv) in enumerate(outer):
            tag=f'outer{k+1}';cache=out/f'{tag}_{name.replace(" ","_")}_sonuc.json'
            if cache.exists():cv.append(json.loads(cache.read_text(encoding='utf-8')));continue
            log('NESTED',name,k+1);fi=tr[it];vi=tr[iv]
            p,t=tune(name,X.iloc[fi],y.iloc[fi],tag,out);m=FoldModel(name,p).fit(X.iloc[fi],y.iloc[fi]);pr=m.predict_proba(X.iloc[vi])[:,1]
            row={'model':name,'fold':k+1,'params':p,**metrics(y.iloc[vi],pr)};dump(cache,row);cv.append(row)
            pd.DataFrame({'row':vi,'y':y.iloc[vi].values,'probability':pr}).to_csv(out/f'{tag}_{name.replace(" ","_")}_tahmin.csv',index=False)
            log('OUTER DONE',name,k+1,row['roc_auc'])
    pd.DataFrame(cv).to_csv(out/'nested_cv.csv',index=False)
    results=[];preds={};fitted={};selected={}
    for name in NAMES:
        log('FINAL',name);p,t=tune(name,X.iloc[tr],y.iloc[tr],'final',out);start=time.perf_counter();m=FoldModel(name,p).fit(X.iloc[tr],y.iloc[tr]);elapsed=time.perf_counter()-start;pr=m.predict_proba(X.iloc[te])[:,1]
        results.append({'model':name,'evaluation':'random_050','fit_seconds':elapsed,**metrics(y.iloc[te],pr)})
        results.append({'model':name,'evaluation':'random_selected_threshold',**metrics(y.iloc[te],pr,t)})
        preds[name]=pr;fitted[name]=m;selected[name]={'params':p,'threshold':t};joblib.dump(m,out/f'{name.replace(" ","_")}.joblib')
        restored=joblib.load(out/f'{name.replace(" ","_")}.joblib');assert np.allclose(pr,restored.predict_proba(X.iloc[te])[:,1])
    pd.DataFrame({'row':te,'report_id':d.report_id.iloc[te].values,'y':y.iloc[te].values,**preds}).to_csv(out/'tum_test_tahminleri.csv',index=False)
    dump(out/'secilen_ayarlar.json',selected)
    # Bootstrap paired AUC differences conditional on fixed models and this historical test.
    rng=np.random.default_rng(RS);yt=y.iloc[te].to_numpy();pairs=list(itertools.combinations(NAMES,2));boots={pair:[] for pair in pairs};aucboots={n:[] for n in NAMES}
    for b in range(1000):
        ix=rng.integers(0,len(te),len(te));scores={n:roc_auc_score(yt[ix],preds[n][ix]) for n in NAMES}
        for n in NAMES:aucboots[n].append(scores[n])
        for pair in pairs:boots[pair].append(scores[pair[0]]-scores[pair[1]])
    stats=[]
    for aa,bb in pairs:
        gooda=(preds[aa]>=.5)==yt;goodb=(preds[bb]>=.5)==yt;b=int((gooda&~goodb).sum());c=int((~gooda&goodb).sum());raw=binomtest(b,b+c,.5).pvalue if b+c else 1.
        stats.append({'model_A':aa,'model_B':bb,'auc_difference':roc_auc_score(yt,preds[aa])-roc_auc_score(yt,preds[bb]),'ci95_low':float(np.quantile(boots[(aa,bb)],.025)),'ci95_high':float(np.quantile(boots[(aa,bb)],.975)),'b':b,'c':c,'mcnemar_exact_p':raw})
    order=np.argsort([r['mcnemar_exact_p'] for r in stats]);prev=0.
    for j,i in enumerate(order):prev=max(prev,min(1.,(len(stats)-j)*stats[i]['mcnemar_exact_p']));stats[i]['mcnemar_holm_p']=prev
    pd.DataFrame(stats).to_csv(out/'eslestirilmis_karsilastirma.csv',index=False);dump(out/'auc_ci95.json',{n:np.quantile(v,[.025,.975]).tolist() for n,v in aucboots.items()})
    # Chronological sensitivity: all tuning confined to pre-2025 rows.
    past=np.where(dates<'2025-01-01')[0];future=np.where(dates>='2025-01-01')[0]
    for name in ['CatBoost','LightGBM']:
        log('TEMPORAL',name);p,t=tune(name,X.iloc[past],y.iloc[past],'temporal_pre2025',out);m=FoldModel(name,p).fit(X.iloc[past],y.iloc[past]);pr=m.predict_proba(X.iloc[future])[:,1]
        results.append({'model':name,'evaluation':'temporal_050',**metrics(y.iloc[future],pr)})
        pd.DataFrame({'row':future,'y':y.iloc[future].values,'probability':pr}).to_csv(out/f'{name}_zaman_tahmin.csv',index=False)
        log('NO COUNTRY',name);nx=X.drop(columns='country_clean');p,t=tune(name,nx.iloc[tr],y.iloc[tr],'no_country',out);m=FoldModel(name,p).fit(nx.iloc[tr],y.iloc[tr]);pr=m.predict_proba(nx.iloc[te])[:,1];results.append({'model':name,'evaluation':'no_country_050',**metrics(y.iloc[te],pr)})
    pd.DataFrame(results).to_csv(out/'metrikler.csv',index=False);dump(out/'metrikler.json',results)
    # Current models, same sample, no historical SHAP file reuse.
    sample=X.iloc[te].sample(1000,random_state=RS);sub=[]
    for name in ['CatBoost','LightGBM']:
        m=fitted[name];log('EXPLAIN',name)
        if name=='CatBoost':sv=m.model.get_feature_importance(Pool(sample,cat_features=CAT),type='ShapValues');raw=m.model.predict(sample,prediction_type='RawFormulaVal')
        else:sv=m.model.predict(m.encode(sample),pred_contrib=True);raw=m.model.predict(m.encode(sample),raw_score=True)
        assert np.allclose(sv.sum(axis=1),raw,atol=1e-5)
        pd.DataFrame(sv[:,:-1],columns=X.columns,index=sample.index).to_csv(out/f'{name}_shap_1000.csv')
        pd.DataFrame({'feature':X.columns,'mean_abs_shap':np.abs(sv[:,:-1]).mean(axis=0)}).sort_values('mean_abs_shap',ascending=False).to_csv(out/f'{name}_shap_onem.csv',index=False)
        pi=permutation_importance(m,X.iloc[te],yt,scoring=lambda est,xx,yy:roc_auc_score(yy,est.predict_proba(xx)[:,1]),n_repeats=5,random_state=RS)
        pd.DataFrame({'feature':X.columns,'auc_drop':pi.importances_mean,'std':pi.importances_std}).sort_values('auc_drop',ascending=False).to_csv(out/f'{name}_permutation.csv',index=False)
        for col in ['country_clean','drug_group','age_missing','indication_group']:
            for val,idx in X.iloc[te].groupby(col).indices.items():
                yy=yt[idx];zz=preds[name][idx]>=.5;tn,fp,fn,tp=confusion_matrix(yy,zz,labels=[0,1]).ravel();sub.append({'model':name,'feature':col,'group':val,'n':len(idx),'serious_n':int(tp+fn),'FN':int(fn),'FP':int(fp),'fn_rate':float(fn/(tp+fn)) if tp+fn else None,'fp_rate':float(fp/(fp+tn)) if fp+tn else None})
    pd.DataFrame(sub).to_csv(out/'alt_grup_hata_oranlari.csv',index=False)
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.figure(figsize=(7,5))
    for n in NAMES:f,t,_=roc_curve(yt,preds[n]);plt.plot(f,t,label=f'{n} {roc_auc_score(yt,preds[n]):.4f}')
    plt.plot([0,1],[0,1],'k--',alpha=.4);plt.xlabel('Yanlis pozitif orani');plt.ylabel('Duyarlilik');plt.legend();plt.tight_layout();plt.savefig(out/'roc.png',dpi=160);plt.close()
    for n in ['CatBoost','LightGBM']:
        im=pd.read_csv(out/f'{n}_shap_onem.csv').sort_values('mean_abs_shap');plt.figure(figsize=(7,4));plt.barh(im.feature,im.mean_abs_shap);plt.xlabel('Ortalama mutlak SHAP (log-odds)');plt.title(n+' guncel model');plt.tight_layout();plt.savefig(out/f'{n}_shap.png',dpi=160);plt.close()
    dump(out/'tamamlandi.json',{'status':'complete','bootstrap':1000,'all_saved_models_verified':True,'shap_additivity_verified':True})
    log('COMPLETE')

if __name__=='__main__':
    with threadpool_limits(limits=4):main()
