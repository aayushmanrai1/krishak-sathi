"""A tiny in-memory stand-in for the few MongoDB calls the one-time-code code uses (for tests only)."""
import itertools

from pymongo.errors import DuplicateKeyError as DupKey

_ids = itertools.count(1)


def _match(doc, query):
    for key, want in query.items():
        have = doc.get(key)
        if isinstance(want, dict):
            for op, val in want.items():
                if op == "$gt" and not (have is not None and have > val):
                    return False
                if op == "$lt" and not (have is not None and have < val):
                    return False
                if op == "$gte" and not (have is not None and have >= val):
                    return False
                if op == "$lte" and not (have is not None and have <= val):
                    return False
                if op == "$in" and have not in val:
                    return False
                if op == "$ne" and have == val:
                    return False
        elif have != want:
            return False
    return True


class Cursor:
    def __init__(self, docs):
        self.docs = docs

    def sort(self, field, direction):
        self.docs = sorted(self.docs, key=lambda d: d[field], reverse=direction < 0)
        return self

    def skip(self, n):
        self.docs = self.docs[n:]
        return self

    def limit(self, n):
        self.docs = self.docs[:n]
        return self

    def __iter__(self):
        return iter(self.docs)


class Collection:
    def __init__(self, unique=None):
        self.docs = []
        self.unique = unique

    def insert_one(self, doc):
        doc.setdefault("_id", next(_ids))
        # pymongo 4.20+ needs an error message here; DupKey() with no message raises TypeError instead.
        if self.unique and any(d.get(self.unique) == doc.get(self.unique) for d in self.docs):
            raise DupKey(f"E11000 duplicate key ({self.unique}) in fake database")
        if any(d["_id"] == doc["_id"] for d in self.docs):
            raise DupKey("E11000 duplicate key (_id) in fake database")
        self.docs.append(doc)
        return type("R", (), {"inserted_id": doc["_id"]})

    def _find(self, query):
        return [d for d in self.docs if _match(d, query or {})]

    def find(self, query=None, projection=None):
        return Cursor(self._find(query))

    def find_one(self, query=None, projection=None, sort=None):
        found = self._find(query)
        if sort:
            field, direction = sort[0]
            found.sort(key=lambda d: d[field], reverse=direction < 0)
        return found[0] if found else None

    def count_documents(self, query):
        return len(self._find(query))

    def update_one(self, query, change, upsert=False):
        found = self._find(query)
        if found:
            found[0].update(change.get("$set", {}))
        elif upsert:  # like MongoDB: a new document from the query's plain values plus $set
            self.insert_one({**{k: v for k, v in query.items() if not isinstance(v, dict)}, **change.get("$set", {})})
        return type("R", (), {"modified_count": 1 if found else 0})

    def update_many(self, query, change):
        found = self._find(query)
        for d in found:
            d.update(change.get("$set", {}))
        return type("R", (), {"modified_count": len(found)})

    def delete_many(self, query):  # noqa
        gone = self._find(query)
        self.docs = [d for d in self.docs if d not in gone]

    def delete_one(self, query):
        found = self._find(query)
        if found:
            self.docs.remove(found[0])

    def find_one_and_delete(self, query):
        found = self._find(query)
        if found:
            self.docs.remove(found[0])
            return found[0]
        return None


class FakeDb:
    def __getattr__(self, name):  # any other collection starts empty
        if name.startswith("__"):
            raise AttributeError(name)
        made = Collection()
        setattr(self, name, made)
        return made

    def __init__(self):
        self.otps = Collection()
        self.used_proofs = Collection()
        self.remember_tokens = Collection(unique="token_hash")
        self.users = Collection(unique="phone")
