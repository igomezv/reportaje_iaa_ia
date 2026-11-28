"""Bibliometric exploration of AI/ML in astrophysics across refereed journals using NASA ADS."""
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
OUT = Path('astro_results_v3')
TOKEN_FILE = Path('token.txt')
TOKEN = os.environ.get('ADS_API_TOKEN')
if not TOKEN and TOKEN_FILE.exists():
    TOKEN = TOKEN_FILE.read_text(encoding='utf-8').strip() or None
URL = 'https://api.adsabs.harvard.edu/v1/search/query'
ASTRO = 'database:astronomy'
REVIEW_EXCLUDE = (' AND doctype:article -bibstem:RPPh -bibstem:RvMP -bibstem:ARAA -bibstem:AREPS -bibstem:"A&ARv"'
                  ' -bibstem:PhR -bibstem:LRR -bibstem:NewAR -title:review -title:"review article"')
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
    'Other / Unclassified': 'Otros',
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
    'Generative models': 'Modelos generativos',
    'Unspecified': 'Sin especificar',
}

METHOD_MERGE = {
    'MLP / dense networks': 'Neural networks (unspecified)',
    'CNN': 'Neural networks (unspecified)',
    'RNN / LSTM / GRU': 'Neural networks (unspecified)',
    'DBSCAN / HDBSCAN': 'Clustering (unspecified)',
    'K-means': 'Clustering (unspecified)',
    'GAN': 'Generative models',
    'Diffusion models': 'Generative models',
}

def query_ads():
    if not TOKEN:
        raise SystemExit('Set ADS_API_TOKEN or paste your token into TOKEN.')
    OUT.mkdir(exist_ok=True)
    base = f'year:{START}-{END} AND {ASTRO}{REVIEW_EXCLUDE}'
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
                response = session.get(URL, params={'q': query, 'fl': 'bibcode,title,abstract,keyword,year,author,aff,doi,citation_count', 'rows': 200, 'start': start, 'sort': 'bibcode asc'}, timeout=90)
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
ML_PATTERN = re.compile('|'.join([re.escape(t) for t in TERMS] + list(METHODS.values()) + [GENERAL]), re.I)
METHODS_HEADING = re.compile(r'(?:<BR\s*/?>\s*)?Methods\s*:', re.I)
METHODS_END = re.compile(r'<BR\s*/?>\s*(?:Results|Conclusions|Aims)\s*:', re.I)

def core_ml_evidence(title, abstract):
    if ML_PATTERN.search(str(title or '')):
        return True
    abstract = str(abstract or '')
    match = METHODS_HEADING.search(abstract)
    if not match:
        return False
    section = METHODS_END.split(abstract[match.end():], maxsplit=1)[0]
    return bool(ML_PATTERN.search(section))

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
        core = core_ml_evidence(title, abstract)
        eligible = bool(strong or re.search(GENERAL,text,re.I) or (INCLUDE_STATISTICAL and methods))
        rows.append(dict(bibcode=d['bibcode'], year=int(d['year']), citations=int(d.get('citation_count') or 0), title=title, abstract=abstract, keywords=keywords, authors=join(d.get('author')), affiliations=join(d.get('aff')), primary_area=primary, areas='; '.join(areas or ['Unclassified']), methods='; '.join(methods or ['Unspecified']), ads_url='https://ui.adsabs.harvard.edu/abs/'+d['bibcode']+'/abstract', core_ml=int(core), include=int(eligible), screening_reason='ML terminology detected' if eligible else 'No explicit ML evidence or statistical methods only'))
    if not rows:
        print('No results. Check astronomy query and filters.'); return
    df = pd.DataFrame(rows)
    df.to_csv(OUT/'publications.csv',index=False,encoding='utf-8-sig')
    plot_results(df)

def plot_results(df):
    df = df[pd.to_numeric(df['include'], errors='coerce').eq(1)].copy()
    if 'primary_area' not in df:
        raise ValueError('Use a v2 CSV with primary_area, or rerun the ADS search.')
    top5 = df.sort_values(['citations','year'],ascending=[False,False]).head(5).copy()
    top5.insert(0,'rank',range(1,len(top5)+1))
    top5['journal'] = top5['bibcode'].astype(str).str.extract(r'^\d{4}([A-Za-z&]+)')
    top5[['rank','bibcode','journal','year','citations','title','ads_url']].to_csv(OUT/'top5_citations.csv',index=False)
    yearly = df.groupby('year').size().reindex(range(START,END+1),fill_value=0)
    areas = df['primary_area'].fillna('Unclassified').replace('', 'Unclassified').value_counts()
    known = areas.drop('Unclassified', errors='ignore')
    top = known.head(5).copy()
    other = known.iloc[5:].sum() + areas.get('Unclassified',0)
    if other: top.loc['Other / Unclassified'] = other
    counts = Counter()
    for value in df['methods'].fillna('Unspecified'):
        labels = {x.strip() for x in str(value).split(';') if x.strip()}
        if len(labels)>1: labels.discard('Unspecified')
        labels = {METHOD_MERGE.get(x,x) for x in labels}
        counts.update(labels or {'Unspecified'})
    methods = pd.Series(dict(counts.most_common()),dtype=int)
    def save(fig,name):
        fig.tight_layout()
        for ext in ['png','pdf']: fig.savefig(OUT/f'{name}.{ext}',dpi=300,bbox_inches='tight')
        return fig
    yearly.to_csv(OUT/'01_publications.csv',header=['publications'])
    for data,name in ((top,'02_areas'),(methods,'03_algorithms')):
        total=int(data.sum())
        percentages=data/total*100 if total else data.astype(float)
        pd.DataFrame({'count':data,'percentage':percentages}).to_csv(OUT/f'{name}.csv')
    bar_color = '#8dd3c7'
    pie_cmap = plt.get_cmap('Set3')
    def pie_colors(n):
        return [pie_cmap(i % pie_cmap.N) for i in range(n)]
    def draw_yearly(ax,show_title=True,labelsize=25):
        bars=ax.bar(yearly.index.astype(str),yearly.values,color=bar_color)
        ax.bar_label(bars,padding=2,fontsize=labelsize); ax.margins(y=.10)
        ax.set_ylabel('Publicaciones',fontsize=labelsize); ax.tick_params(labelsize=labelsize)
        if show_title: ax.set_title('Publicaciones de IA/ML en astrofísica por año (revistas arbitradas)')
    def draw_pie(ax,data,title,denominator,label_map,show_title=True,fontsize=21):
        total=int(data.sum())
        percentages=data/total*100 if total else data.astype(float)
        if total:
            wedges,_=ax.pie(data.values,startangle=90,counterclock=False,colors=pie_colors(len(data)),wedgeprops={'edgecolor':'white','linewidth':1})
            labels=[f'{label_map.get(k,k)}: {v:.1f}%' for k,v in percentages.items()]
            ax.legend(wedges,labels,loc='center left',bbox_to_anchor=(.95,.4),frameon=False,fontsize=fontsize,borderaxespad=0.3/10,borderpad=0.3/5)
        else: ax.text(.5,.5,'Sin publicaciones incluidas',ha='center',transform=ax.transAxes)
        if show_title: ax.set_title(f'{title}\n{denominator}: {total}')
    fig,ax=plt.subplots(figsize=(9,5)); draw_yearly(ax); fig1=save(fig,'01_publications')
    fig,ax=plt.subplots(figsize=(10,6)); draw_pie(ax,top,'Áreas de investigación principales','Publicaciones',AREA_LABELS); fig2=save(fig,'02_areas')
    fig,ax=plt.subplots(figsize=(10,6)); draw_pie(ax,methods,'Métodos mencionados en las publicaciones','Asignaciones de método (incluidas las no especificadas)',METHOD_LABELS); fig3=save(fig,'03_algorithms')
    combo=plt.figure(figsize=(40,8))
    combo.suptitle('IA en astrofísica',fontsize=48,y=0.97)
    outer=combo.add_gridspec(1,3,wspace=0)
    draw_yearly(combo.add_subplot(outer[0]),show_title=False,labelsize=25)
    for i,(data,label_map) in enumerate([(top,AREA_LABELS),(methods,METHOD_LABELS)],start=1):
        inner=outer[i].subgridspec(1,2,width_ratios=[1,1.15],wspace=0)
        draw_pie(combo.add_subplot(inner[0]),data,'','',label_map,show_title=False,fontsize=27 if i==1 else 25)
    combo.tight_layout()
    for ext in ['png','pdf']: combo.savefig(OUT/f'04_combined.{ext}',dpi=300,bbox_inches='tight')
    for fig in (fig1,fig2,fig3): plt.close(fig)
    plt.close(combo)
    print(f'{len(df)} publications included; {int(methods.sum())} method assignments. Output: {OUT.resolve()}')
    print('\nTop 5 cited papers:')
    for _,r in top5.iterrows():
        print(f"{r['rank']}. {r['citations']} citations | {r['journal']} {r['year']} | {r['title']} | {r['ads_url']}")

if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--reviewed-csv',type=Path,help='Regenerate plots from manually reviewed CSV without querying ADS')
    args=parser.parse_args()
    if args.reviewed_csv:
        OUT.mkdir(exist_ok=True); plot_results(pd.read_csv(args.reviewed_csv))
    else: main()
