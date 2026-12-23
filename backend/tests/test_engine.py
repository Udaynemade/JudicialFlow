from app.engine import fuzzy_priority, priority_band, optimize_schedule

def test_score_is_bounded():
    c={"age_days":5000,"severity":9,"complexity":8,"public_interest":7,"vulnerability":10}
    assert 0 <= fuzzy_priority(c) <= 100

def test_priority_band():
    assert priority_band(80)=="High"
    assert priority_band(50)=="Medium"
    assert priority_band(20)=="Standard"

def test_optimizer_returns_permutation():
    cases=[{"priority_score":x,"hearing_minutes":30,"age_days":x} for x in [20,90,50,75]]
    order,history=optimize_schedule(cases,population_size=12,generations=10)
    assert sorted(order)==[0,1,2,3]
    assert history
