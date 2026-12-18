"""Step 25 — local Streamlit interface. Run from the project root."""
from pathlib import Path
import json
import streamlit as st
import pandas as pd
from scripts import demo_support as d

ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title='RAG Evaluation Framework',page_icon='📚',layout='wide')
st.title('RAG Evaluation Framework')
st.caption('Gamage Recruiters | Interactive demonstration | Frozen evaluation, Python documentation 3.11 / 3.14')
page=st.sidebar.radio('Navigate',['Evaluation overview','Question explorer','Report figures','RAG playground','Quality assurance'])
st.sidebar.caption('Saved results are read-only. Live demo requests are separate from evaluated results.')

def safe_error(exc):
    st.error(f'Unable to complete this action ({type(exc).__name__}). Check the Step 24 report, local dependencies, frozen artifacts and .env configuration. No raw exception or credentials are displayed.')


def summary_table(frame, fields):
    out=frame[['category','context_mode',*fields]].copy()
    for field in fields: out[field]=out[field].map(d.format_rate)
    st.dataframe(out,hide_index=True,use_container_width=True)


def render_record(record):
    response=record.get('response') or {}
    outcome=record['outcome']
    cols=st.columns(3)
    cols[0].metric('Outcome',outcome)
    cols[1].metric('Sources',record['source_count'])
    cols[2].metric('Context words',record['context_words'])
    if outcome=='preview':
        st.info('Retrieval preview only: no answer generated and no Gemini API request made.')
    elif outcome=='success' and record.get('contract_pass') is True:
        st.caption('Response status: '+response['status']+' | Structural checks passed; factual correctness is not automatically verified.')
        st.text(record['validated_answer'])
    else:
        st.warning('No validated answer. Outcome retained as an unsuccessful response.')
        if response:
            with st.expander('Inspect unvalidated parsed response'):
                st.json(response)
        if record.get('contract_issues'): st.json(record['contract_issues'])
    if response.get('missing_information'):
        st.write('Missing information');st.json(response['missing_information'])
    cited=set(response.get('citations',[]))
    for source in record['sources']:
        sid=source['source_id']
        title=f"{sid} | Python {source['python_version']} | {source['module']} | {source['section_title']}"
        with st.expander(title+(' | cited' if sid in cited else '')):
            st.text(source['chunk_id']);st.text(source['source_url']);st.text(source['text'])
    if not record['sources']: st.caption('No supplied sources.')
    if record.get('generation'):
        with st.expander('Generation metadata'):
            # Explicit allowlist avoids rendering unexpected client metadata.
            g=record['generation'];st.json({k:g.get(k) for k in ('model','model_version','request_id','usage','attempts','latency_ms','finish_reason','http_status') if k in g})
    with st.expander('Latency and prompt metadata'):
        st.json({k:record.get(k) for k in ('prompt_version','prompt_sha256','retrieval_ms','total_latency_ms','prompt_characters')})


if page=='RAG playground':
    st.header('RAG playground')
    st.write('Try a new question against the frozen retrieval configuration. No evaluation labels or oracle answers are used by the generation pipeline.')
    example=st.selectbox('Example question',['Write your own',*d.EXAMPLES])
    with st.form('query_form'):
        question=st.text_area('Question',value='' if example=='Write your own' else example,max_chars=1000,key='question_'+str(example))
        mode=st.radio('Mode',['Retrieval preview (no Gemini)','Live Gemini generation'])
        confirmed=st.checkbox('I understand live mode sends my question and retrieved document text to Gemini and may use API quota. Do not enter confidential information.')
        submitted=st.form_submit_button('Run question')
    if submitted:
        st.session_state.pop('demo_record',None)
        try:
            with st.spinner('Executing selected mode…'):
                st.session_state.demo_record=d.run_query(ROOT,question,live=mode=='Live Gemini generation',confirmed=confirmed)
        except Exception as exc: safe_error(exc)
    if 'demo_record' in st.session_state:
        record=st.session_state.demo_record
        st.caption('Last submitted question (not the current unsent form): '+record['question'])
        render_record(record)
        if st.button('Clear result'):
            st.session_state.pop('demo_record',None);st.rerun()
    st.caption('Preview and live modes require the locally built indexes and cached embedding model. Live mode requires the existing Gemini API key. Demo results are not included in the held-out metrics.')
else:
    try:
        data=d.load_dashboard(ROOT)
    except Exception as exc:
        safe_error(exc);st.stop()
    summary=data['summary']
    if page=='Evaluation overview':
        st.header('Held-out evaluation')
        st.caption('60 reviewed question pairs | original retrieval and oracle context')
        metrics=['end_to_end_correctness','end_to_end_status_accuracy','pooled_faithfulness','hallucinated_response','citation_accuracy','context_relevance']
        overall=summary[summary.category=='overall'].set_index('context_mode')
        columns=st.columns(3)
        for col,key,label in zip(columns,metrics[:3],['Correctness','Status accuracy','Pooled faithfulness']):
            base=overall.loc['retrieved',key];oracle=overall.loc['oracle',key]
            col.metric(label+' — original',d.format_rate(base));col.metric(label+' — oracle',d.format_rate(oracle))
        measure=st.selectbox('Compare category metric',metrics)
        plot=summary.pivot(index='category',columns='context_mode',values=measure).reindex([*d.CATEGORIES,'overall'])
        st.bar_chart(plot)
        st.caption('Undefined values remain N/A; oracle context uses reference evidence and is not a deployable retrieval method.')
        summary_table(summary,metrics+['contract_success','abstention_precision','abstention_recall','over_abstention'])
        st.subheader('Failure indicators')
        subset=data['failures'].query("category == 'overall'").copy();subset['rate']=subset.rate.map(d.format_rate)
        st.dataframe(subset,hide_index=True,use_container_width=True)
    elif page=='Question explorer':
        st.header('Saved question-level comparison')
        cat=st.selectbox('Category',d.CATEGORIES)
        filtered=data['pairs'].query('category == @cat')
        issues_only=st.checkbox('Show correctness or status failures in either condition')
        if issues_only:
            filtered=filtered[(filtered.retrieved_end_to_end_correctness<1)|(filtered.oracle_end_to_end_correctness<1)|(filtered.retrieved_end_to_end_status_accuracy<1)|(filtered.oracle_end_to_end_status_accuracy<1)]
        if filtered.empty:
            st.info('No questions match these filters.');st.stop()
        qid=st.selectbox('Question',filtered.question_id.tolist(),format_func=lambda q:q+' — '+data['audit'][q]['question'])
        case=data['audit'][qid];p=filtered.set_index('question_id').loc[qid]
        st.text(case['question']);st.subheader('Reference answer (review only)');st.text(case['reference_answer'])
        st.write('Paired diagnosis: '+case['correctness_diagnosis'])
        st.write('Missing original evidence groups: '+(case['missing_evidence_groups'] or 'None recorded'))
        cols=st.columns(2)
        for col,m,title in zip(cols,d.MODES,['Original RAG','Oracle context']):
            with col:
                st.subheader(title)
                st.metric('Reviewed end-to-end correctness',d.format_rate(p[f'{m}_end_to_end_correctness']))
                st.metric('End-to-end status accuracy',d.format_rate(p[f'{m}_end_to_end_status_accuracy']))
                try: render_record(d.saved_record(ROOT,data,cat,m,qid))
                except Exception as exc: safe_error(exc)
                st.write('Reviewer explanation');st.text(case[m]['review_notes'])
                with st.expander('Failure flags and claim audit'):
                    st.json({k:case[m][k] for k in ('flags','unsupported_or_contradicted_claims','non_supporting_citations')})
    elif page=='Report figures':
        st.header('Report-ready figures')
        split=st.radio('Evaluation split',['held-out','development'],horizontal=True)
        rows=data['index'].query('split == @split').to_dict('records')
        selection=st.selectbox('Figure',rows,format_func=lambda r:r['figure'])
        try:
            image=d.figure_bytes(ROOT,data,selection)
            st.image(image,caption=selection['description'],use_container_width=True)
            st.download_button('Download PNG',image,file_name=selection['png'],mime='image/png')
        except Exception as exc: safe_error(exc)
    else:
        st.header('Quality assurance')
        report=data['qa'];st.success('Saved QA status: '+report['status'])
        st.caption('Recorded '+report['timestamp_utc']+' | Not a new test execution')
        st.json(report['test_counts'])
        st.dataframe(pd.DataFrame(report['checks']),hide_index=True,use_container_width=True)
        st.write('Recorded Python version: '+report['python'])
        st.json(report['package_versions'])
