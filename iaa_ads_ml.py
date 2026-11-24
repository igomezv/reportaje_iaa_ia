"""Bibliometric exploration of AI/ML at IAA-CSIC using NASA ADS."""
import os
import re
from pathlib import Path
from datetime import date
from collections import Counter
import requests
import pandas as pd
import matplotlib.pyplot as plt

END = date.today().year
START = END - 4
REFEREED = True
OUT = Path('iaa_ads_results')
TOKEN = 'UlcXlCgZfYGZ2aDcPaDiro7539LAo3Bry5AerZdU'
URL = 'https://api.adsabs.harvard.edu/v1/search/query'
AFF = '(aff:"Instituto de Astrofísica de Andalucía" OR aff:"Instituto de Astrofisica de Andalucia" OR aff:"Institute of Astrophysics of Andalusia" OR aff:"IAA-CSIC")'
# ADS search phrases; broad terms require manual screening.
TERMS = ['machine learning', 'deep learning', 'artificial intelligence', 'neural network', 'neural networks', 'clustering', 'symbolic regression', 'random forest', 'random forests', 'support vector machine', 'Gaussian process', 'Gaussian processes', 'gradient boosting', 'XGBoost', 'autoencoder', 'autoencoders', 'transformer', 'transformers', 'diffusion model', 'generative adversarial network', 'reinforcement learning', 'unsupervised learning', 'supervised learning', 'anomaly detection', 'DBSCAN', 'HDBSCAN', 'k-means', 'self-organizing map', 'convolutional neural network', 'principal component analysis']
AREAS = {
 'Asteroseismology': r'asteroseism\w*|helioseism\w*|stellar oscillation\w*|pulsating star\w*',
 'Exoplanets': r'exoplanet\w*|extrasolar planet\w*|planetary transit\w*|planet detection|hot jupiter\w*',
 'Stellar astrophysics': r'stellar|\bstars?\b|white dwarf\w*|brown dwarf\w*|supernova\w*',
 'Galaxies and AGN': r'galax\w*|\bagn\b|quasar\w*|active galactic nuclei',
 'Cosmology': r'cosmolog\w*|dark energy|dark matter|cosmic microwave background|large.scale structure',
 'Solar physics': r'\bsolar\b|\bsun\b|sunspot\w*',
 'Solar system': r'asteroid\w*|comet\w*|solar system|trans.neptunian|planetary atmosphere\w*|meteor\w*',
 'Interstellar medium': r'interstellar|molecular cloud\w*|\bism\b|dust emission',
 'High-energy astrophysics': r'gamma.ray|x.ray|black hole\w*|neutron star\w*|gravitational wave\w*',
 'Instrumentation and surveys': r'instrumentation|adaptive optics|source extraction|telescope calibration|survey pipeline',
}
METHODS = {
 'Random forest': r'random forests?',
 'Symbolic regression': r'symbolic\s*regression|\bpysr\b',
 'Clustering (unspecified)': r'\bclustering\b',
 'K-means': r'\bk[ -]?means\b',
 'DBSCAN / HDBSCAN': r'\bh?dbscan\b',
 'Gaussian processes': r'gaussian processes|gaussian process\b',
 'Support vector machines': r'support vector machines?|\bsvms?\b',
 'Gradient boosting': r'gradient boost\w*|xgboost|lightgbm|catboost',
 'CNN': r'convolutional neural networks?|\bcnns?\b',
 'RNN / LSTM / GRU': r'recurrent neural networks?|\brnns?\b|\blstm\b|\bgru\b',
 'Transformers': r'\btransformers?\b|attention mechanism',
 'Autoencoders': r'auto[ -]?encoders?|\bvaes?\b',
 'GAN': r'generative adversarial networks?|\bgans?\b',
 'Diffusion models': r'diffusion models?|denoising diffusion',
 'MLP / dense networks': r'multi[ -]?layer perceptrons?|\bmlps?\b|fully connected neural networks?',
 'Neural networks (unspecified)': r'neural networks?|deep learning',
 'PCA': r'principal component analysis|\bpca\b',
 'Self-organizing maps': r'self.organizing maps?',
 'Reinforcement learning': r'reinforcement learning',
 'Decision trees': r'decision trees?',
}

def query_ads():
    if not TOKEN:
        raise SystemExit('Set ADS_API_TOKEN before running.')
    terms = ' OR '.join(f'title:"{t}" OR abs:"{t}" OR keyword:"{t}"' for t in TERMS)
    query = f'{AFF} AND year:{START}-{END} AND database:astronomy AND ({terms})'
    if REFEREED:
        query += ' AND property:refereed'
    print(query)
    docs = []
    with requests.Session() as session:
        session.headers['Authorization'] = f'Bearer {TOKEN}'
        while True:
            response = session.get(URL, params={'q':query, 'fl':'bibcode,title,abstract,keyword,year,author,aff,doi', 'rows':200, 'start':len(docs), 'sort':'bibcode asc'}, timeout=90)
            response.raise_for_status()
            result = response.json()['response']
            batch = result['docs']
            docs.extend(batch)
            print(f'{len(docs)} / {result["numFound"]}')
            if not batch or len(docs) >= result['numFound']:
                break
    (OUT / 'query.txt').write_text(query, encoding='utf-8')
    return docs

def join(value):
    return ' '.join(map(str,value)) if isinstance(value,list) else str(value or '')

def classify(text, patterns):
    return [name for name, pattern in patterns.items() if re.search(pattern,text,re.I)]

def main():
    OUT.mkdir(exist_ok=True)
    docs = query_ads()
    rows = []
    for d in {d['bibcode']:d for d in docs}.values():
        title, abstract, keywords = [join(d.get(k)) for k in ('title','abstract','keyword')]
        text = ' '.join([title, abstract, keywords])
        areas = classify(text, AREAS)
        methods = classify(text, METHODS)
        if any(x in methods for x in ['K-means','DBSCAN / HDBSCAN']):
            if 'Clustering (unspecified)' in methods: methods.remove('Clustering (unspecified)')
        if any(x in methods for x in ['CNN','RNN / LSTM / GRU','Transformers','Autoencoders','GAN','Diffusion models','MLP / dense networks']):
            if 'Neural networks (unspecified)' in methods: methods.remove('Neural networks (unspecified)')
        rows.append(dict(bibcode=d['bibcode'], year=int(d['year']), title=title, abstract=abstract, keywords=keywords, authors=join(d.get('author')), affiliations=join(d.get('aff')), areas='; '.join(areas or ['Unclassified']), methods='; '.join(methods or ['Unspecified']), ads_url='https://ui.adsabs.harvard.edu/abs/'+d['bibcode']+'/abstract', include=1))
    if not rows:
        print('No results. Check affiliation query and filters.'); return
    df = pd.DataFrame(rows)
    df.to_csv(OUT/'publications.csv',index=False,encoding='utf-8-sig')
    plot_results(df)

def plot_results(df):
    df = df[df['include']==1]
    yearly = df.groupby('year').size().reindex(range(START,END+1),fill_value=0)
    def counts(column, exclude):
        c = Counter(label.strip() for value in df[column].fillna('') for label in set(value.split(';')) if label.strip() and label.strip() not in exclude)
        return pd.Series(dict(c.most_common()),dtype=int)
    areas = counts('areas', {'Unclassified'})
    methods = counts('methods', {'Unspecified'})
    for data,name,title,horizontal in [(yearly,'01_publications','IAA-CSIC: AI/ML publications by year',False),(areas.head(5),'02_areas','Five most frequent research areas',True),(methods,'03_algorithms','Methods mentioned in publications',True)]:
        data.to_csv(OUT/f'{name}.csv',header=['publications'])
        fig,ax = plt.subplots(figsize=(9,max(4,0.38*len(data)+1.5) if horizontal else 5))
        if horizontal:
            bars=ax.barh(data.index[::-1],data.values[::-1]); ax.set_xlabel('Publications')
        else:
            bars=ax.bar(data.index.astype(str),data.values); ax.set_ylabel('Publications')
        ax.bar_label(bars,padding=3); ax.margins(x=0.15,y=0.15)
        ax.set_title(title); fig.tight_layout()
        for ext in ['png','pdf']: fig.savefig(OUT/f'{name}.{ext}',dpi=300,bbox_inches='tight')
        plt.close(fig)
    print(f'{len(df)} publications included. Output: {OUT.resolve()}')

if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--reviewed-csv',type=Path,help='Regenerate plots from manually reviewed CSV without querying ADS')
    args=parser.parse_args()
    if args.reviewed_csv:
        OUT.mkdir(exist_ok=True); plot_results(pd.read_csv(args.reviewed_csv))
    else: main()
