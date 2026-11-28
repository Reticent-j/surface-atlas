"""Validate the source archives and construct the inspection image catalog."""

from contextlib import closing
from hashlib import file_digest, sha256
from io import BytesIO
from pathlib import Path
from pickle import Unpickler
from shutil import copyfileobj
from tempfile import NamedTemporaryFile, TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

import numpy as np
from PIL import Image

from ..common import BUILD, DB, RAW, REPORTS, connect, records, write_json

BASE = "https://data.vicos.si/datasets/KSDD/"
PHOTOS = "KolektorSDD.zip"
SPLITS = "KolektorSDD-training-splits.zip"
HASHES = {
    PHOTOS: "65dc621693418585de9c4467d1340ea7958a6181816f0dc2883a1e8b61f9d4dc",
    SPLITS: "8ec637bf01be6d97254d9885abea9e5f32eda0387ebc356be24ab6bc0c3b0db2",
}


def verify(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Checksum mismatch in {path}. Remove it and fetch again.")


def fetch():
    RAW.mkdir(parents=True, exist_ok=True)
    for name, checksum in HASHES.items():
        path = RAW / name
        if path.exists():
            verify(path, checksum)
            continue
        with NamedTemporaryFile(dir=RAW, delete=False) as stream:
            temp = Path(stream.name)
        try:
            with (
                urlopen(BASE + name, timeout=90) as response,
                temp.open("wb") as stream,
            ):
                copyfileobj(response, stream)
            verify(temp, checksum)
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


class PrimitiveReader(Unpickler):
    def find_class(self, module, name):
        raise ValueError("The fold manifest must contain only primitive values")


def official_folds():
    with ZipFile(RAW / SPLITS) as archive:
        train, test, population = PrimitiveReader(
            BytesIO(archive.read("split.pyb"))
        ).load()
    folds = {}
    for fold, members in enumerate(test):
        if set(train[fold]) != set(population) - set(members):
            raise ValueError("Train/test membership mismatch")
        for item in members:
            if item in folds:
                raise ValueError(f"{item} appears in multiple holdouts")
            folds[item] = fold
    if set(folds) != set(population):
        raise ValueError("Incomplete holdout coverage")
    return folds


def mask_key(image_key):
    return image_key[:-4] + "_label.bmp"


def populate(db):
    db.executescript(Path(__file__).with_name("schema.sql").read_text())
    db.executemany(
        "INSERT INTO component VALUES (?,?)", sorted(official_folds().items())
    )
    with ZipFile(RAW / PHOTOS) as archive:
        images = sorted(n for n in archive.namelist() if n.endswith(".jpg"))
        masks = {n for n in archive.namelist() if n.endswith(".bmp")}
        if masks != {mask_key(n) for n in images}:
            raise ValueError("Orphaned or missing image/mask pair")
        for key in images:
            item, name = key.split("/")
            data = archive.read(key)
            with (
                Image.open(BytesIO(data)) as image,
                Image.open(BytesIO(archive.read(mask_key(key)))) as mask,
            ):
                image.load()
                if image.size != mask.size:
                    raise ValueError(f"Mask dimensions differ for {key}")
                marked = int(np.count_nonzero(np.asarray(mask.convert("L"))))
                db.execute(
                    "INSERT INTO view VALUES (?,?,?,?,?,?,?)",
                    (
                        item,
                        int(name[4:-4]),
                        key,
                        *image.size,
                        marked,
                        sha256(data).hexdigest(),
                    ),
                )
    if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise ValueError("Warehouse integrity check failed")


def run():
    for name, digest in HASHES.items():
        verify(RAW / name, digest)
    BUILD.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=BUILD) as tmp:
        candidate = Path(tmp) / "catalog.sqlite"
        with closing(connect(candidate)) as db, db:
            populate(db)
            summary = {
                "components": records(
                    db, "SELECT * FROM component_quality ORDER BY component_id"
                ),
                "positions": records(
                    db, "SELECT * FROM position_profile ORDER BY position"
                ),
                "duplicates": records(
                    db, "SELECT * FROM duplicate_audit ORDER BY retained"
                ),
                "folds": records(
                    db,
                    """SELECT fold, COUNT(DISTINCT component_id) AS components,
                    COUNT(*) AS views, SUM(positive) AS marked FROM analysis_view GROUP BY fold""",
                ),
                "pixel_totals": records(
                    db,
                    """SELECT SUM(width*height) AS pixels,
                    SUM(marked_pixels) AS marked FROM view""",
                )[0],
            }
        candidate.replace(DB)
    write_json(REPORTS / "catalog.json", summary)
    print(f"Catalog: {len(summary['components'])} physical components")
