from app.services.auth_service import init_default_roles


class _ScalarResult:
    def __init__(self, values: list[str]) -> None:
        self._values = values

    def all(self) -> list[str]:
        return self._values


class _FakeSession:
    def __init__(self) -> None:
        self.role_codes: set[str] = set()
        self.commit_calls = 0

    def scalars(self, _query):
        return _ScalarResult(list(self.role_codes))

    def add(self, role) -> None:
        self.role_codes.add(role.role_code)

    def commit(self) -> None:
        self.commit_calls += 1


def test_init_default_roles_is_idempotent() -> None:
    db = _FakeSession()

    init_default_roles(db)
    init_default_roles(db)

    assert db.role_codes == {"ADMIN", "EDITOR", "OPERATOR"}
    assert db.commit_calls == 2
