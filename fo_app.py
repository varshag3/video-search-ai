import fiftyone as fo
import fiftyone.zoo as foz
from twelvelabs import TwelveLabs
import os
from dotenv import load_dotenv

load_dotenv()

client = TwelveLabs(api_key=os.getenv("TWELVELABS_API_KEY"))

# Load video dataset
dataset = foz.load_zoo_dataset("quickstart-video", max_samples=5)

# Create index once
INDEX_NAME = "hackathon-index"

index_id = None
for idx in client.indexes.list():
    if getattr(idx, "index_name", None) == INDEX_NAME:
        index_id = idx.id
        break

if not index_id:
    index = client.indexes.create(
        index_name=INDEX_NAME,
        models=[
            {"model_name": "marengo3.0", "model_options": ["visual", "audio"]},
            {"model_name": "pegasus1.2", "model_options": ["visual", "audio"]},
        ],
    )
    index_id = index.id


# Process each video
for sample in dataset:
    video_path = sample.filepath

    print("Processing:", video_path)

    # Upload
    with open(video_path, "rb") as f:
        asset = client.assets.create(method="direct", file=f)

    # Index
    indexed = client.indexes.indexed_assets.create(
        index_id=index_id,
        asset_id=asset.id,
    )

    # Wait
    while True:
        indexed = client.indexes.indexed_assets.retrieve(
            index_id=index_id,
            indexed_asset_id=indexed.id,
        )
        if indexed.status == "ready":
            break

    # Summary
    result = client.analyze(
        video_id=indexed.id,
        prompt="Give a short summary of this video."
    )

    summary = result.data

    # Add to FiftyOne
    sample["summary"] = summary
    sample.save()


# Launch FiftyOne UI
session = fo.launch_app(dataset)
session.wait()