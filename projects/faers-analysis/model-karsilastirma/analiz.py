"""Shared deterministic feature preparation and metric calculation."""
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score,precision_score,recall_score,f1_score,roc_auc_score,average_precision_score,confusion_matrix,brier_score_loss

CAT = ['sex_clean','country_clean','drug_group','indication_group','route_clean']

def prepare_features(d):
    x = pd.DataFrame(index=d.index)
    x['age_years'] = pd.to_numeric(d.age_years, errors='coerce')
    x.loc[~x.age_years.between(0,120),'age_years'] = np.nan
    x['age_missing'] = x.age_years.isna().astype(int)
    x['receive_year'] = pd.to_numeric(d.receive_year,errors='raise')
    x['sex_clean'] = pd.to_numeric(d.sex,errors='coerce').map({1:'Male',2:'Female'}).fillna('Unknown')
    drug = d.drug_name.fillna('').astype(str).str.upper()
    x['drug_group'] = np.select([drug.str.contains(t,regex=False) for t in ['OZEMPIC','WEGOVY','RYBELSUS']],['Ozempic','Wegovy','Rybelsus'],default='Other semaglutide')
    ind = d.indication.fillna('').astype(str).str.upper().str.strip()
    x['indication_group'] = np.select([ind.eq('')|ind.str.contains('UNKNOWN INDICATION',regex=False),ind.str.contains('TYPE 2 DIABETES',regex=False),ind.eq('DIABETES MELLITUS'),ind.str.contains('OBESITY',regex=False),ind.str.contains('WEIGHT',regex=False),ind.str.contains('GLUCOSE|GLYCOSYLATED|INSULIN RESISTANCE|GLUCOSE TOLERANCE',regex=True)],['Unknown','Type 2 diabetes','Diabetes mellitus','Obesity','Weight management','Metabolic / glucose'],default='Other')
    x['country_clean'] = d.country.fillna('Unknown').astype(str).str.strip().str.upper()
    x['route_clean'] = d.route.map(lambda v: 'Unknown' if pd.isna(v) else str(int(float(v)))) if pd.api.types.is_numeric_dtype(d.route) else d.route.fillna('Unknown').astype(str)
    return x

def metrics(y,p,t=.5):
    z=(p>=t).astype(int)
    tn,fp,fn,tp=confusion_matrix(y,z,labels=[0,1]).ravel()
    return dict(accuracy=accuracy_score(y,z),precision=precision_score(y,z,zero_division=0),recall=recall_score(y,z,zero_division=0),f1=f1_score(y,z,zero_division=0),roc_auc=roc_auc_score(y,p),average_precision=average_precision_score(y,p),brier=brier_score_loss(y,p),specificity=float(tn/(tn+fp)),threshold=float(t),TN=int(tn),FP=int(fp),FN=int(fn),TP=int(tp),n=len(y))
