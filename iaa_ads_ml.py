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
OUT = Path('iaa_ads_results_v3')
TOKEN_FILE = Path('token.txt')
TOKEN = os.environ.get('ADS_API_TOKEN')
if not TOKEN and TOKEN_FILE.exists():
    TOKEN = TOKEN_FILE.read_text(encoding='utf-8').strip() or None
URL = 'https://api.adsabs.harvard.edu/v1/search/query'
AFF = '(aff:"Instituto de Astrofísica de Andalucía" OR aff:"Instituto de Astrofisica de Andalucia" OR aff:"Institute of Astrophysics of Andalusia" OR aff:"IAA-CSIC")'
# ADS search phrases; broad terms require manual screening.
TERMS = ['machine learning', 'deep learning', 'artificial intelligence', 'neural network', 'neural networks', 'clustering algorithm', 'cluster analysis', 'hierarchical clustering', 'spectral clustering', 'density-based clustering', 'unsupervised clustering', 'symbolic regression', 'random forest', 'random forests', 'support vector machine', 'Gaussian process', 'Gaussian processes', 'gradient boosting', 'XGBoost', 'autoencoder', 'autoencoders', 'transformer architecture', 'vision transformer', 'transformer model', 'diffusion model', 'generative adversarial network', 'reinforcement learning', 'unsupervised learning', 'supervised learning', 'anomaly detection', 'DBSCAN', 'HDBSCAN', 'k-means', 'self-organizing map', 'convolutional neural network', 'principal component analysis', 'decision tree', 'multilayer perceptron', 'PySR', 'symbolicregression']
AREAS = {
 'Asteroseismology': r'asteroseism\w*|stellar oscillation\w*|pulsating star\w*',
 'Exoplanets': r'exoplanet\w*|extrasolar planet\w*|planetary transit\w*|planet detection|hot jupiter\w*',
 'Stellar astrophysics': r'stellar (?:activity|oscillation|evolution|spectr|parameter|rotation|variability|atmosphere|binary|mass)\w*|\bstars?\b|white dwarf\w*|brown dwarf\w*|supernova\w*',
 'Galaxies and AGN': r'galax\w*|\bagn\b|quasar\w*|active galactic nuclei',
 'Cosmology': r'cosmolog\w*|dark energy|dark matter|cosmic microwave background|large.scale structure',
 'Solar physics': r'helioseism\w*|solar (?:activity|physics|corona|wind|flare|magnetic|photosphere|oscillation)\w*|\bsun\b|sunspot\w*',
 'Solar system': r'asteroid\w*|comet\w*|solar system|trans.neptunian|planetary atmosphere\w*|meteor\w*',
 'Interstellar medium': r'interstellar|molecular cloud\w*|\bism\b|dust emission',
 'High-energy astrophysics': r'gamma.ray|x.ray|black hole\w*|neutron star\w*|gravitational wave\w*',
 'Instrumentation and surveys': r'instrumentation|adaptive optics|source extraction|telescope calibration|survey pipeline',
}
METHODS = {
 'Random forest': r'random forests?',
 'Symbolic regression': r'symbolic[\s-]*regression|\bpysr\b',
 'Clustering (unspecified)': r'clustering algorithms?|cluster analysis|hierarchical clustering|spectral clustering|density.based clustering|unsupervised clustering',
 'K-means': r'\bk[ -]?means\b',
 'DBSCAN / HDBSCAN': r'\bh?dbscan\b',
 'Gaussian processes': r'gaussian processes|gaussian process\b',
 'Support vector machines': r'support vector machines?|\bsvms?\b',
 'Gradient boosting': r'gradient boost\w*|xgboost|lightgbm|catboost',
 'CNN': r'convolutional neural networks?|\bcnns?\b',
 'RNN / LSTM / GRU': r'recurrent neural networks?|\brnns?\b|\blstm\b|\bgru\b',
 'Transformers': r'transformer (?:models?|architectures?|networks?|encoders?|decoders?)|vision transformers?|attention mechanism',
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

AREA_LABELS = {
    'Asteroseismology': 'Asterosismología',
    'Exoplanets': 'Exoplanetas',
    'Stellar astrophysics': 'Astrofísica estelar',
    'Galaxies and AGN': 'Galaxias y AGN',
    'Cosmology': 'Cosmología',
    'Solar physics': 'Física solar',
    'Solar system': 'Sistema solar',
    'Interstellar medium': 'Medio interestelar',
    'High-energy astrophysics': 'Astrofísica de altas energías',
    'Instrumentation and surveys': 'Instrumentación y sondeos',
    'Other': 'Otros',
    'Unclassified': 'Sin clasificar',
}

METHOD_LABELS = {
    'Random forest': 'Bosques aleatorios',
    'Symbolic regression': 'Regresión simbólica',
    'Clustering (unspecified)': 'Agrupamiento',
    'K-means': 'K-means',
    'DBSCAN / HDBSCAN': 'DBSCAN / HDBSCAN',
    'Gaussian processes': 'Procesos gaussianos',
    'Support vector machines': 'Máquinas de vectores soporte',
    'Gradient boosting': 'Gradient boosting',
    'CNN': 'CNN',
    'RNN / LSTM / GRU': 'RNN / LSTM / GRU',
    'Transformers': 'Transformers',
    'Autoencoders': 'Autoencoders',
    'GAN': 'GAN',
    'Diffusion models': 'Modelos de difusión',
    'MLP / dense networks': 'MLP / redes densas',
    'Neural networks (unspecified)': 'Redes neuronales',
    'PCA': 'PCA',
    'Self-organizing maps': 'Mapas autoorganizados',
    'Reinforcement learning': 'Aprendizaje por refuerzo',
    'Decision trees': 'Árboles de decisión',
    'Unspecified': 'Sin especificar',
}

def query_ads():
    if not TOKEN:
        raise SystemExit('Set ADS_API_TOKEN or paste your token into TOKEN.')
    OUT.mkdir(exist_ok=True)
    base = f'{AFF} AND year:{START}-{END} AND database:astronomy'
    if REFEREED:
        base += ' AND property:refereed'
    batch_size = 5
    queries = []
    unique = {}
    with requests.Session() as session:
        session.headers['Authorization'] = f'Bearer {TOKEN}'
        for i in range(0, len(TERMS), batch_size):
            terms = ' OR '.join(f'title:"{t}" OR abs:"{t}" OR keyword:"{t}"' for t in TERMS[i:i+batch_size])
            query = f'{base} AND ({terms})'
            queries.append(query)
            start = 0
            while True:
                response = session.get(URL, params={'q': query, 'fl': 'bibcode,title,abstract,keyword,year,author,aff,doi', 'rows': 200, 'start': start, 'sort': 'bibcode asc'}, timeout=90)
                if not response.ok:
                    print(f'ADS HTTP {response.status_code}: {response.text}')
                    print(f'Failed query: {query}')
                    response.raise_for_status()
                result = response.json()['response']
                batch = result['docs']
                for doc in batch:
                    unique[doc['bibcode']] = doc
                start += len(batch)
                print(f'Batch {i//batch_size+1}: {start}/{result["numFound"]}; unique total: {len(unique)}')
                if start >= result['numFound']:
                    break
                if not batch:
                    raise RuntimeError('ADS returned an empty page before all results were retrieved.')
    (OUT / 'query.txt').write_text('\n\n'.join(queries), encoding='utf-8')
    return list(unique.values())

def join(value):
    return ' '.join(map(str,value)) if isinstance(value,list) else str(value or '')

def classify(text, patterns):
    return [name for name, pattern in patterns.items() if re.search(pattern,text,re.I)]

# Optional: include traditional statistical techniques as standalone evidence.
INCLUDE_STATISTICAL = False
GENERAL = r'machine[ -]learning|deep[ -]learning|artificial intelligence|(?:un|semi[ -]?)?supervised learning|foundation models?|anomaly detection'

def primary_area(title, abstract, keywords):
    # Title and keywords carry more weight than incidental abstract mentions.
    scores = {name: 5*len(re.findall(p,title,re.I)) + 3*len(re.findall(p,keywords,re.I)) + min(3,len(re.findall(p,abstract,re.I))) for name,p in AREAS.items()}
    # Prefer specific subfields over generic stellar terms on a tie.
    best = max(scores, key=scores.get)
    return best if scores[best] else 'Unclassified'

def main():
    OUT.mkdir(exist_ok=True)
    docs = query_ads()
    rows = []
    for d in {d['bibcode']:d for d in docs}.values():
        title, abstract, keywords = [join(d.get(k)) for k in ('title','abstract','keyword')]
        text = ' '.join([title, abstract, keywords])
        areas = classify(text, AREAS)
        primary = primary_area(title, abstract, keywords)
        methods = classify(text, METHODS)
        if any(x in methods for x in ['K-means','DBSCAN / HDBSCAN']):
            if 'Clustering (unspecified)' in methods: methods.remove('Clustering (unspecified)')
        if any(x in methods for x in ['CNN','RNN / LSTM / GRU','Transformers','Autoencoders','GAN','Diffusion models','MLP / dense networks']):
            if 'Neural networks (unspecified)' in methods: methods.remove('Neural networks (unspecified)')
        strong = set(methods) - {'Gaussian processes', 'PCA'}
        eligible = bool(strong or re.search(GENERAL,text,re.I) or (INCLUDE_STATISTICAL and methods))
        rows.append(dict(bibcode=d['bibcode'], year=int(d['year']), title=title, abstract=abstract, keywords=keywords, authors=join(d.get('author')), affiliations=join(d.get('aff')), primary_area=primary, areas='; '.join(areas or ['Unclassified']), methods='; '.join(methods or ['Unspecified']), ads_url='https://ui.adsabs.harvard.edu/abs/'+d['bibcode']+'/abstract', include=int(eligible), screening_reason='ML terminology detected' if eligible else 'No explicit ML evidence or statistical methods only'))
    if not rows:
        print('No results. Check affiliation query and filters.'); return
    df = pd.DataFrame(rows)
    df.to_csv(OUT/'publications.csv',index=False,encoding='utf-8-sig')
    plot_results(df)

def plot_results(df):
    df = df[pd.to_numeric(df['include'], errors='coerce').eq(1)].copy()
    if 'primary_area' not in df:
        raise ValueError('Use a v2 CSV with primary_area, or rerun the ADS search.')
    yearly = df.groupby('year').size().reindex(range(START,END+1),fill_value=0)
    areas = df['primary_area'].fillna('Unclassified').replace('', 'Unclassified').value_counts()
    known = areas.drop('Unclassified', errors='ignore')
    top = known.head(5).copy()
    if known.iloc[5:].sum(): top.loc['Other'] = known.iloc[5:].sum()
    if areas.get('Unclassified',0): top.loc['Unclassified'] = areas['Unclassified']
    counts = Counter()
    for value in df['methods'].fillna('Unspecified'):
        labels = {x.strip() for x in str(value).split(';') if x.strip()}
        if len(labels)>1: labels.discard('Unspecified')
        counts.update(labels or {'Unspecified'})
    methods = pd.Series(dict(counts.most_common()),dtype=int)
    def save(fig,name):
        fig.tight_layout()
        for ext in ['png','pdf']: fig.savefig(OUT/f'{name}.{ext}',dpi=300,bbox_inches='tight')
        plt.close(fig)
    yearly.to_csv(OUT/'01_publications.csv',header=['publications'])
    fig,ax=plt.subplots(figsize=(9,5))
    bars=ax.bar(yearly.index.astype(str),yearly.values)
    ax.bar_label(bars,padding=3); ax.margins(y=.15)
    ax.set_ylabel('Publicaciones'); ax.set_title('IAA-CSIC: publicaciones candidatas de IA/ML por año')
    save(fig,'01_publications')
    def pie(data,name,title,denominator,label_map):
        total=int(data.sum())
        percentages=data/total*100 if total else data.astype(float)
        pd.DataFrame({'count':data,'percentage':percentages}).to_csv(OUT/f'{name}.csv')
        fig,ax=plt.subplots(figsize=(10,6))
        if total:
            wedges,_=ax.pie(data.values,startangle=90,counterclock=False,wedgeprops={'edgecolor':'white','linewidth':1})
            labels=[f'{label_map.get(k,k)}: {v:.1f}%' for k,v in percentages.items()]
            ax.legend(wedges,labels,loc='center left',bbox_to_anchor=(1,.5),frameon=False,fontsize=9)
        else: ax.text(.5,.5,'Sin publicaciones incluidas',ha='center',transform=ax.transAxes)
        ax.set_title(f'{title}\n{denominator}: {total}')
        save(fig,name)
    pie(top,'02_areas','Áreas de investigación principales','Publicaciones',AREA_LABELS)
    pie(methods,'03_algorithms','Métodos mencionados en las publicaciones','Asignaciones de método (incluidas las no especificadas)',METHOD_LABELS)
    print(f'{len(df)} publications included; {int(methods.sum())} method assignments. Output: {OUT.resolve()}')

if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--reviewed-csv',type=Path,help='Regenerate plots from manually reviewed CSV without querying ADS')
    args=parser.parse_args()
    if args.reviewed_csv:
        OUT.mkdir(exist_ok=True); plot_results(pd.read_csv(args.reviewed_csv))
    else: main()
