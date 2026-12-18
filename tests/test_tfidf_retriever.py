import pytest
from src.retrieval.tfidf_retriever import TfidfRetriever


def chunk(cid, text):
    return {'chunk_id': cid, 'document_id': cid, 'retrieval_text': text, 'text': text}


@pytest.fixture
def retriever():
    return TfidfRetriever([chunk('a', 'Python 3.11 queue get blocking'),
                           chunk('b', 'Python 3.14 queue shutdown'),
                           chunk('c', 'SQLite database connection')])


def test_relevant_result(retriever):
    assert retriever.search('queue shutdown', 1)[0]['chunk_id'] == 'b'


def test_version_token(retriever):
    assert retriever.search('3.14', 1)[0]['chunk_id'] == 'b'
    assert '3.14' in retriever.vectorizer.vocabulary_


def test_score_order_and_ranks(retriever):
    hits = retriever.search('Python queue', 5)
    scores = [h['score'] for h in hits]
    assert scores == sorted(scores, reverse=True)
    assert all(0 < s <= 1 for s in scores)
    assert [h['rank'] for h in hits] == list(range(1, len(hits)+1))
    assert len(hits) == 2


def test_unknown_query(retriever):
    assert retriever.search('xyzzyplugh') == []


def test_invalid_inputs(retriever):
    for q, k in [('', 5), ('queue', 0), ('queue', -1), ('queue', True)]:
        with pytest.raises(ValueError):
            retriever.search(q, k)


def test_stable_ties():
    r = TfidfRetriever([chunk('b', 'same text'), chunk('a', 'same text')])
    assert [h['chunk_id'] for h in r.search('same')] == ['b', 'a']


def test_save_reload_and_stale_index(retriever, tmp_path):
    p = tmp_path / 'index.joblib'
    retriever.save(p, 'source-hash')
    loaded = TfidfRetriever.load(p, 'source-hash')
    assert loaded.search('queue') == retriever.search('queue')
    with pytest.raises(ValueError, match='collection changed'):
        TfidfRetriever.load(p, 'new-hash')


def test_duplicate_ids():
    with pytest.raises(ValueError, match='Duplicate'):
        TfidfRetriever([chunk('a', 'one'), chunk('a', 'two')])
