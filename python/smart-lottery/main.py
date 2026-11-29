import pandas as pd
import os
import hashlib


def pick_weighted_items_no_duplicate(csv_file, n, seed=None):
    """
    Pick n items from a CSV file with weighted probabilities without duplicates.
    The CSV file should have two columns: 'name' and 'weight'.
    @param csv_file: Path to the CSV file containing items and their weights.
    @param n: Number of items to pick.
    @param seed: Optional random seed for reproducibility. If None, the selection will be random each time.
    @return: A list of dictionaries with 'name' and 'weight' of the picked
    """
    df = pd.read_csv(csv_file)

    if df.empty:
        raise ValueError("CSV file is empty.")

    if "name" not in df.columns or "weight" not in df.columns:
        raise ValueError("CSV must contain 'name' and 'weight' columns.")

    df["weight"] = pd.to_numeric(df["weight"], errors="raise")

    if (df["weight"] < 0).any():
        raise ValueError("Weights cannot be negative.")

    if (df["weight"] == 0).all():
        raise ValueError("All weights are zero.")

    if n > len(df):
        raise ValueError("n cannot be larger than the number of items.")

    picked = df.sample(n=n, weights="weight", replace=False, random_state=seed)

    return picked[["name", "weight"]].to_dict(orient="records")


def reproduceable_random_seed_generator(public_value, init_value, data_source_value=None):
    """
    Generate a reproducible random seed based on the provided values.
    @param public_value: A value that can be shared publicly (e.g., HSI last 4 digits).
    @param init_value: An initial value that can be set by the user and will be published.
    @param data_source_value: A value generated from data source using SHA-256 or MD5.
                              Accept input as string; if None, will not be used.
    """
    if public_value is None or init_value is None:
        raise ValueError("public_value and init_value cannot be None.")

    parts = [
        str(public_value).strip(),
        str(init_value).strip(),
    ]

    if data_source_value is not None:
        parts.append(str(data_source_value).strip())

    seed_material = "|".join(parts)

    seed_hash = hashlib.sha256(seed_material.encode("utf-8")).hexdigest()

    seed = int(seed_hash, 16) % (2**32)

    return seed


def generate_sha256_hash_from_file(file_path):
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


if __name__ == "__main__":
    CSV_FILE_NAME = "items_sameweight.csv"
    NUM_ITEMS = 3
    CSV_FILE = os.path.join(os.path.dirname(__file__), CSV_FILE_NAME)

    PUBLIC_VALUE = "1234"          # Example: HSI last 4 digits
    INIT_VALUE = "Florian_Brand"   # Example: published initial value

    FILE_HASH = generate_sha256_hash_from_file(CSV_FILE)
    SEED = reproduceable_random_seed_generator(
        PUBLIC_VALUE,
        INIT_VALUE,
        FILE_HASH
    )

    print("File SHA-256:", FILE_HASH)
    print("Seed:", SEED)

    result = pick_weighted_items_no_duplicate(CSV_FILE, NUM_ITEMS, seed=SEED)

    print("Giveway Winners!")
    for item in result:
        print(f'{item["name"]} (weight={item["weight"]})')
    print("Congratulations to the winners!")

    print(f"\nPUBLIC_VALUE: {PUBLIC_VALUE}, INIT_VALUE: {INIT_VALUE}, FILE_HASH: {FILE_HASH}, SEED: {SEED}, NUM_ITEMS: {NUM_ITEMS}, EXECUTED_AT: {pd.Timestamp.now()}")