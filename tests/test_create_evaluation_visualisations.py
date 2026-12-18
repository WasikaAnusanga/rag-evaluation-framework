"""Offline visualisation tests; fixtures are synthetic, not measured performance."""
import pandas as pd
import numpy as np
import pytest
import matplotlib.pyplot as plt
from scripts import create_evaluation_visualisations as v


def sample_pairs():
    rows=[]
    for cat,status in zip(v.CATS,v.STATUS):
        for i in range(15):
            rows.append(dict(question_id=f'{cat}-{i}',category=cat,retrieved_end_to_end_correctness=1.,oracle_end_to_end_correctness=1.,retrieved_end_to_end_status_accuracy=1,oracle_end_to_end_status_accuracy=1,retrieved_status=status,oracle_status=status,correctness_delta=0.))
    return pd.DataFrame(rows)


def test_balanced_pairs():
    v.validate_pairs(sample_pairs())


def test_duplicate_pairs_rejected():
    p=sample_pairs();p.loc[1,'question_id']=p.loc[0,'question_id']
    with pytest.raises(ValueError,match='balanced pairs'):v.validate_pairs(p)


def test_delta_mismatch_rejected():
    p=sample_pairs();p.loc[0,'correctness_delta']=.5
    with pytest.raises(ValueError,match='deltas'):v.validate_pairs(p)


def test_confusion_retains_missing_and_zero_cells():
    p=sample_pairs();p.loc[0,'retrieved_status']=None
    m=v.status_matrix(p,'retrieved')
    assert m.shape==(4,5) and m.to_numpy().sum()==60
    assert m.loc['fully_answerable','no_response']==1 and m.loc['fully_answerable','answered']==14
    assert m.loc['fully_answerable','conflicting_information']==0


def test_na_not_plotted_as_zero():
    fig,ax=plt.subplots()
    try:
        v.grouped(ax,[[np.nan,0],[1,np.nan]],['A','B'])
        assert len(ax.patches)==2
        assert sum(t.get_text()=='N/A' for t in ax.texts)==2
    finally:plt.close(fig)


def test_modified_artifact_rejected(tmp_path):
    p=tmp_path/'a.csv';p.write_text('original');h=v.sha(p);v.verify(tmp_path,{'a.csv':h});p.write_text('modified')
    with pytest.raises(ValueError,match='checksum mismatch'):v.verify(tmp_path,{'a.csv':h})
