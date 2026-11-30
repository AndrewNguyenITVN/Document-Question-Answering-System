from app.config import Settings
from app.reranker import DisabledRerankerService


def test_disabled_reranker_does_not_hold_model_and_preserves_dense_order():
    service = DisabledRerankerService(Settings(reranker_enabled=False))
    candidates = [('first', 0.9), ('second', 0.7)]

    assert not hasattr(service, 'model')
    assert service.device == 'disabled'
    assert service.rerank('question', candidates, 1) == [('first', 0.9, 0.9)]
