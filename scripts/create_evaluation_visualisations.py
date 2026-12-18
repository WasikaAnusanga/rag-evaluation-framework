"""Step 23: report-ready plots from verified, frozen evaluation outputs; offline only."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parents[1]
DEST = 'outputs/visualisations/step23'
CATS = ['fully_answerable','partially_answerable','unanswerable','conflicting']
LABELS = ['Fully answerable','Partially answerable','Unanswerable','Conflicting']
MODES = ['retrieved','oracle']
STATUS = ['answered','partially_answered','insufficient_information','conflicting_information']
STATUS_SHORT = ['Answered','Partial','Abstain','Conflict','No response']
COLORS = ['#475569','#087f8c']
QUALITY = ['end_to_end_correctness','end_to_end_status_accuracy','pooled_faithfulness','citation_accuracy','context_relevance','hallucinated_response','over_abstention','contract_success']
QUALITY_LABELS = ['End-to-end correctness','End-to-end status accuracy','Pooled faithfulness','Macro citation accuracy','Macro context relevance','Hallucinated response rate','Over-abstention rate','Contract success']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(root, hashes):
    for name, expected in hashes.items():
        path = root / name
        if not path.is_file() or sha(path) != expected:
            raise ValueError(f'Missing or checksum mismatch: {name}')


def checked_manifest(root, relative, hashes, *, outputs_from_root=False):
    path = root / relative
    m = json.loads(path.read_text(encoding='utf-8-sig'))
    base = root if outputs_from_root else path.parent
    outputs = m['output_hashes']
    verify(base, outputs)
    hashes[relative] = sha(path)
    hashes.update({(base / n).relative_to(root).as_posix(): h for n,h in outputs.items()})
    return m


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_pairs(pairs):
    require(len(pairs)==60 and pairs.question_id.is_unique and pairs.category.value_counts().to_dict()=={c:15 for c in CATS}, 'Expected 60 distinct balanced pairs.')
    for mode in MODES:
        require(pairs[f'{mode}_end_to_end_correctness'].isin([0,.5,1]).all(), 'Invalid correctness scores.')
        require(pairs[f'{mode}_end_to_end_status_accuracy'].isin([0,1]).all(), 'Invalid status scores.')
        require(pairs[f'{mode}_status'].dropna().isin(STATUS).all(), 'Invalid response status.')
    require(np.allclose(pairs.correctness_delta,pairs.oracle_end_to_end_correctness-pairs.retrieved_end_to_end_correctness), 'Incorrect paired deltas.')


def status_matrix(pairs, mode):
    actual = pairs[f'{mode}_status'].fillna('no_response')
    result = pd.crosstab(pairs.category,actual).reindex(index=CATS,columns=STATUS+['no_response'],fill_value=0)
    require(result.to_numpy().sum()==len(pairs), 'Status matrix lost records.')
    return result


def load(root):
    hashes={}
    md='outputs/metrics/'
    cm=checked_manifest(root,md+'retrieval_comparison_manifest.json',hashes)
    om=checked_manifest(root,md+'retrieval_optimization_manifest.json',hashes,outputs_from_root=True)
    require(cm['split']==om['split']=='dev' and cm['questions']==12 and om['configurations']==48 and not cm['final_test_loaded'] and not om['final_test_loaded'], 'Unexpected development provenance.')
    require(sha(root/md/'retrieval_metrics_manifest.json')==cm['step10_manifest_sha256'], 'Step 10 manifest changed.')
    hashes[md+'retrieval_metrics_manifest.json']=cm['step10_manifest_sha256']
    verify(root,{'config/retrieval_config.json':om['frozen_config_sha256'],'data/evaluation/development_questions.jsonl':om['development_labels_sha256']})
    hashes.update({'config/retrieval_config.json':om['frozen_config_sha256'],'data/evaluation/development_questions.jsonl':om['development_labels_sha256']})
    verify(root,om['artifact_hashes']); hashes.update(om['artifact_hashes'])
    od='outputs/oracle_evaluation/'
    fm='outputs/failure_analysis/step22/'
    oracle=checked_manifest(root,od+'oracle_metrics_manifest.json',hashes)
    failure=checked_manifest(root,fm+'failure_analysis_manifest.json',hashes)
    require(oracle['questions']==failure['questions']==60 and failure['split']=='test' and failure['condition_rows']==120,'Unexpected held-out provenance.')
    for m in (oracle,failure):
        verify(root,m['input_hashes']); hashes.update(m['input_hashes'])
    # Read only the checksum-covered inputs used in figures.
    def read(path):
        require(path in hashes,'Unverified plot input: '+path)
        return pd.read_csv(root/path,encoding='utf-8-sig')
    dev=read(md+'comparison_metric_summary.csv')
    opt=read(md+'retrieval_optimization_summary.csv')
    pairs=read(od+'oracle_paired_comparison.csv'); validate_pairs(pairs)
    summary=read(od+'oracle_summary.csv')
    failures=read(fm+'failure_summary.csv')
    diagnosis=read(fm+'failure_per_question.csv')
    require(len(summary)==10 and not summary.duplicated(['category','context_mode']).any() and set(zip(summary.category,summary.context_mode))=={(c,m) for c in ['overall',*CATS] for m in MODES},'Incomplete category summary.')
    require(len(diagnosis)==60 and set(diagnosis.question_id)==set(pairs.question_id),'Missing paired diagnosis.')
    require(len(failures)==130 and not failures.duplicated(['category','context_mode','indicator']).any(),'Invalid failure summary.')
    require(len(opt)==240 and len(opt[opt.category=='overall'])==48 and len(opt[(opt.category=='overall') & (opt.config_id==om['selected_config_id'])])==1,'Invalid optimisation summary.')
    for mode in MODES:
        for cat in ['overall',*CATS]:
            p=pairs if cat=='overall' else pairs[pairs.category==cat]
            s=summary[(summary.category==cat)&(summary.context_mode==mode)].iloc[0]
            require(int(s.n_questions)==len(p),'Wrong summary denominator.')
            for metric in ('end_to_end_correctness','end_to_end_status_accuracy'):
                require(np.isclose(s[metric],p[f'{mode}_{metric}'].mean()),'Paired and aggregate metrics disagree.')
    verify(root,hashes)
    return dict(dev=dev,opt=opt,pairs=pairs,summary=summary,failures=failures,diagnosis=diagnosis,selected=om['selected_config_id']),hashes


def grouped(ax, matrix, labels, *, percent=True):
    """NaN receives an explicit N/A label, not a zero-height scored bar."""
    x=np.arange(len(labels)); width=.36
    for j,mode in enumerate(MODES):
        values=np.asarray(matrix[j],dtype=float)
        valid=np.isfinite(values); pos=x+(j-.5)*width
        bars=ax.bar(pos[valid],values[valid],width,color=COLORS[j],label=['Original RAG','Oracle'][j])
        for bar,v in zip(bars,values[valid]):
            ax.annotate(f'{v:.0%}' if percent else f'{v:,.0f}',(bar.get_x()+bar.get_width()/2,bar.get_height()),xytext=(0,3),textcoords='offset points',ha='center',fontsize=8)
        for p in pos[~valid]:ax.annotate('N/A',(p,0),xytext=(0,4),textcoords='offset points',ha='center',fontsize=8,color='#64748b')
    ax.set_xticks(x,labels,rotation=20,ha='right');ax.legend(frameon=False,loc='upper right');ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
    if percent:ax.set_ylim(0,1.19);ax.yaxis.set_major_formatter(PercentFormatter(1))
    else:ax.margins(y=.2)


def render(data,dest):
    dest.mkdir(parents=True,exist_ok=True)
    dev,opt,p,s,f,d=(data[k] for k in ('dev','opt','pairs','summary','failures','diagnosis'))
    index=[]
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':'white','axes.facecolor':'white'})
    def finish(fig, name, split, description):
        try:
            fig.tight_layout(pad=1.5)
            for ext in ('png','svg'):fig.savefig(dest/f'{name}.{ext}',dpi=300,bbox_inches='tight')
        finally:plt.close(fig)
        index.append(dict(figure=name,split=split,description=description,png=name+'.png',svg=name+'.svg'))
    fig,ax=plt.subplots(figsize=(9,5))
    for metric,style in [('evidence_coverage_at_k','-'),('precision_at_k','--')]:
        sub=dev[(dev.category=='overall')&(dev.metric==metric)].sort_values('k')
        require(sub.k.tolist()==[1,3,5,10],'Missing development K values.')
        for col,color,label in [('tfidf_mean',COLORS[0],'TF-IDF'),('faiss_mean',COLORS[1],'Semantic FAISS')]:
            ax.plot(sub.k,sub[col],style,marker='o',color=color,label=f'{label} – {metric.replace("_at_k", "").replace("_"," ")}')
    ax.set(title='Development retrieval performance (12 questions; 9 answerable)',xlabel='Requested K',ylabel='Macro metric',xticks=[1,3,5,10],ylim=(0,1.05));ax.yaxis.set_major_formatter(PercentFormatter(1));ax.grid(alpha=.2);ax.legend(frameon=False)
    finish(fig,'52_development_retrieval_comparison','development','TF-IDF and FAISS evidence coverage and precision across K.')
    fig,ax=plt.subplots(figsize=(9,5));overall=opt[opt.category=='overall']
    for method,g in overall.groupby('method'):ax.scatter(g.mean_context_words,g.evidence_coverage_at_k,label=method,alpha=.65,s=50)
    chosen=overall[overall.config_id==data['selected']].iloc[0]
    ax.scatter(chosen.mean_context_words,chosen.evidence_coverage_at_k,marker='*',s=240,facecolors='none',edgecolors='black',label='Frozen choice',linewidths=1.5)
    ax.set(title='Development optimisation: evidence coverage versus context size',xlabel='Mean context words per question',ylabel='Macro evidence coverage',ylim=(0,1.06));ax.yaxis.set_major_formatter(PercentFormatter(1));ax.legend(frameon=False);ax.grid(alpha=.2)
    finish(fig,'53_development_optimisation_tradeoff','development','48 configurations; highlights saved selection, not a new optimisation.')
    cats=['overall',*CATS]; labels=['Overall',*LABELS]
    def vals(metric):return [[s[(s.category==cat)&(s.context_mode==m)][metric].iloc[0] for cat in cats] for m in MODES]
    for num,metric,title in [(54,'end_to_end_correctness','Held-out end-to-end answer correctness'),(55,'end_to_end_status_accuracy','Held-out end-to-end status accuracy')]:
        fig,ax=plt.subplots(figsize=(10,5));grouped(ax,vals(metric),labels);ax.set_title(title+' (60 paired questions)');finish(fig,f'{num}_{metric}_comparison','held-out',title)
    fig,ax=plt.subplots(figsize=(12,6));grouped(ax,[[s[(s.category=='overall')&(s.context_mode==m)][k].iloc[0] for k in QUALITY] for m in MODES],QUALITY_LABELS);ax.set_title('Held-out generation quality — metric-specific denominators');finish(fig,'56_generation_quality_overview','held-out','Macro and pooled metrics as labelled; lower hallucination and over-abstention are better.')
    matrices=[]
    for num,mode in [(57,'retrieved'),(58,'oracle')]:
        matrix=status_matrix(p,mode); matrices.append(matrix.reset_index().assign(context_mode=mode))
        fig,ax=plt.subplots(figsize=(9,5));im=ax.imshow(matrix.to_numpy(),vmin=0,vmax=15,cmap='Blues');fig.colorbar(im,ax=ax,label='Questions');ax.set_xticks(range(5),STATUS_SHORT);ax.set_yticks(range(4),STATUS_SHORT[:4]);ax.set(xlabel='Actual response status',ylabel='Expected status',title=f'{mode.title()} status confusion matrix (n=60)')
        for i in range(4):
            for j in range(5):
                n=matrix.iloc[i,j];ax.text(j,i,str(n),ha='center',va='center',color='white' if n>8 else 'black')
        finish(fig,f'{num}_{mode}_status_confusion','held-out','Raw parsed statuses; absent responses retained as no response.')
    fig,ax=plt.subplots(figsize=(10,5));grouped(ax,[[p[p.category==cat][f'{m}_evidence_coverage'].mean() for cat in CATS] for m in MODES],LABELS);ax.set_title('Held-out required evidence coverage — unanswerable is N/A');finish(fig,'59_evidence_coverage_comparison','held-out','Oracle coverage is all supplied context, not budget-matched Top-K.')
    indicators=['incomplete_evidence','irrelevant_context_exposure','substantive_error','status_error','over_abstention','unsupported_claim','non_supporting_citation','contract_failure']
    fig,ax=plt.subplots(figsize=(12,6));grouped(ax,[[f[(f.category=='overall')&(f.context_mode==m)&(f.indicator==i)].rate.iloc[0] for i in indicators] for m in MODES],[i.replace('_',' ') for i in indicators]);ax.set_title('Held-out overlapping failure rates (applicable denominators)');finish(fig,'60_failure_rate_comparison','held-out','Overlapping question-level indicators; not additive.')
    fig,ax=plt.subplots(figsize=(10,5));grouped(ax,[[p[p.category==cat][f'{m}_source_count'].sum() for cat in CATS] for m in MODES],LABELS,percent=False);ax.set_title('Total supplied document chunks by category');ax.set_ylabel('Chunks');finish(fig,'61_context_size_comparison','held-out','Context size is descriptive, not a budget-matched benchmark.')
    fig,ax=plt.subplots(figsize=(11,4.5));ordered=p.assign(_cat=pd.Categorical(p.category,CATS,ordered=True)).sort_values(['_cat','question_id']);delta=ordered.correctness_delta.to_numpy();ax.bar(np.arange(60),delta,color=np.where(delta<0,'#b45309',COLORS[1]));ax.axhline(0,color='#64748b',linewidth=.8);ax.set(ylim=(-1.1,1.1),ylabel='Correctness change (percentage points)',xlabel='Question (category blocks of 15)',title=f'Paired correctness changes: {(delta>0).sum()} improved, {(delta==0).sum()} unchanged, {(delta<0).sum()} degraded');ax.yaxis.set_major_formatter(PercentFormatter(1));ax.set_xticks([7,22,37,52],LABELS);ax.grid(axis='y',alpha=.2)
    for i,v in enumerate(delta):
        if v:ax.annotate(ordered.iloc[i].question_id,(i,v),xytext=(0,4 if v>0 else -12),textcoords='offset points',ha='center',fontsize=7,rotation=45)
    finish(fig,'62_paired_correctness_changes','held-out','All 60 paired end-to-end correctness deltas; percentage-point scale.')
    pd.DataFrame(index).to_csv(dest/'figure_index.csv',index=False)
    s.to_csv(dest/'report_generation_summary.csv',index=False)
    f.to_csv(dest/'report_failure_summary.csv',index=False)
    pd.concat(matrices,ignore_index=True).to_csv(dest/'report_status_confusion.csv',index=False)
    d[['question_id','category','correctness_diagnosis','correctness_transition','status_transition','correctness_delta','status_delta']].to_csv(dest/'report_paired_diagnosis.csv',index=False)
    return index


def run(root=ROOT):
    root=Path(root).resolve();data,hashes=load(root);dest=root/DEST
    index=render(data,dest)
    verify(root,hashes)
    hashes['scripts/create_evaluation_visualisations.py']=sha(root/'scripts/create_evaluation_visualisations.py')
    outputs=[name for item in index for name in (item['png'],item['svg'])]+['figure_index.csv','report_generation_summary.csv','report_failure_summary.csv','report_status_confusion.csv','report_paired_diagnosis.csv']
    manifest=dict(questions=60,development_questions=12,figures=len(index),api_calls=0,input_hashes=hashes,output_hashes={n:sha(dest/n) for n in outputs},policy='Descriptive plots only; no tuning; separate splits; undefined values preserved.')
    (dest/'visualisation_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    print(f'VISUALISATIONS COMPLETE — {len(index)} figures; PNG and SVG; no API calls.')
    return manifest

if __name__=='__main__':run()
