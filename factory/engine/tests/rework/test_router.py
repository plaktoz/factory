"""E14, the router's first step (feature-openspec.md section 4B.4): a failure on an edge with `route: owning-tracks` sends
each problem to the track whose scope owns its file, not to every task of the target stage. Written before the router."""

from factory_engine.rework import owning_tracks_for

# A track owns the files its scope matches. A problem names one file.
TRACKS = {"contract": ["api/**"], "backend": ["services/api/**"], "frontend": ["web/**"]}


def test_a_problem_goes_only_to_the_track_whose_scope_owns_its_file():
    assert owning_tracks_for("services/api/render.py", TRACKS) == ["backend"]
    assert owning_tracks_for("web/src/App.tsx", TRACKS) == ["frontend"]


def test_a_contract_file_goes_to_the_contract_track_alone():
    assert owning_tracks_for("api/openapi.yaml", TRACKS) == ["contract"]


def test_a_file_no_track_owns_has_no_owner():
    """Gap G4: a problem in a file no track's scope covers is not routed to any track. It blocks the run for the owner."""
    assert owning_tracks_for("config/settings.py", TRACKS) == []


def test_a_file_two_tracks_own_goes_to_the_first_in_needs_order():
    """Gap G7: a file in two scopes goes to one owner, the first in the order the tracks are listed (their needs order)."""
    shared = {"contract": ["api/**"], "backend": ["api/**", "services/**"]}
    assert owning_tracks_for("api/openapi.yaml", shared) == ["contract"]


def test_a_route_with_no_owner_is_a_block_not_a_reset():
    from factory_engine.rework import route_owning_tracks
    assert route_owning_tracks(["config/settings.py"], TRACKS) == {"blocked": ["config/settings.py"], "routed": {}}


def test_problems_on_two_tracks_are_grouped_so_each_track_gets_only_its_own():
    from factory_engine.rework import route_owning_tracks
    out = route_owning_tracks(["services/api/a.py", "web/b.tsx", "services/api/c.py"], TRACKS)
    assert out == {"blocked": [], "routed": {"backend": ["services/api/a.py", "services/api/c.py"], "frontend": ["web/b.tsx"]}}


# ---- E14/E15: which tracks rerun (feature-openspec.md section 4B.4, step 3: the dependents) ---------------------------

def test_a_routed_track_reruns_with_every_track_that_waits_for_it():
    """A track that needs a routed track also reruns, because it starts from that track's branch. If the contract track
    is routed, the backend and frontend tracks rerun too."""
    from factory_engine.rework import tracks_to_rerun
    needs = {"contract": [], "backend": ["contract"], "frontend": ["contract"]}
    assert tracks_to_rerun(["contract"], needs) == ["contract", "backend", "frontend"]


def test_a_leaf_track_reruns_alone():
    from factory_engine.rework import tracks_to_rerun
    needs = {"contract": [], "backend": ["contract"], "frontend": ["contract"]}
    assert tracks_to_rerun(["backend"], needs) == ["backend"]


def test_dependents_are_found_through_a_chain():
    from factory_engine.rework import tracks_to_rerun
    needs = {"a": [], "b": ["a"], "c": ["b"], "d": []}
    assert tracks_to_rerun(["a"], needs) == ["a", "b", "c"]


def test_the_rerun_order_follows_the_tracks_own_order():
    from factory_engine.rework import tracks_to_rerun
    needs = {"contract": [], "backend": ["contract"], "frontend": ["contract"]}
    assert tracks_to_rerun(["frontend", "backend"], needs) == ["backend", "frontend"]


def test_a_failed_test_goes_to_the_track_whose_scope_holds_its_test_file():
    """G1: classname -> test file (the language profile's rule), then the track whose scope holds that file owns it."""
    from factory_engine.rework import owning_tracks_for_tests
    from factory_engine.toolchains import test_file_for
    profile = {"test_file": "{path}.py"}
    classnames = {"test_total": "tests.billing.test_invoice", "test_page": "tests.web.test_page",
                  "test_bare": ""}
    tracks = {"backend": ["tests/billing/**"], "frontend": ["tests/web/**"]}
    out = owning_tracks_for_tests(classnames, lambda c: test_file_for(profile, c), tracks)
    assert out == {"backend": ["test_total"], "frontend": ["test_page"]}


def test_a_failed_test_with_no_rule_or_no_owner_is_left_for_the_stage():
    from factory_engine.rework import owning_tracks_for_tests
    out = owning_tracks_for_tests({"test_x": "tests.nowhere.test_x"}, lambda c: None, {"backend": ["api/**"]})
    assert out == {}

