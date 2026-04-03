import os
import time
from dotenv import load_dotenv
from twelvelabs import TwelveLabs

load_dotenv()

api_key = os.getenv("TWELVELABS_API_KEY")
client = TwelveLabs(api_key=api_key)

video_path = r"uploads\istockphoto-2189219297-640_adpp_is.mp4"
INDEX_NAME = "hackathon-pegasus-index"

print("1) Finding or creating index with Pegasus + Marengo...")

index_id = None
for idx in client.indexes.list():
    idx_name = getattr(idx, "index_name", None) or getattr(idx, "name", None)
    if idx_name == INDEX_NAME:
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

print("Index ID:", index_id)

print("2) Uploading local video to TwelveLabs as an asset...")
with open(video_path, "rb") as f:
    asset = client.assets.create(
        method="direct",
        file=f,
    )

print("Asset ID:", asset.id)

print("3) Indexing uploaded asset...")
indexed_asset = client.indexes.indexed_assets.create(
    index_id=index_id,
    asset_id=asset.id,
)

print("Indexed asset ID:", indexed_asset.id)

print("4) Waiting for indexing to complete...")
while True:
    indexed_asset = client.indexes.indexed_assets.retrieve(
        index_id=index_id,
        indexed_asset_id=indexed_asset.id,
    )
    print("Index status:", indexed_asset.status)

    if indexed_asset.status == "ready":
        break
    elif indexed_asset.status == "failed":
        raise RuntimeError("Indexing failed")
    time.sleep(5)

print("5) Generating summary with Pegasus...")
result = client.analyze(
    video_id=indexed_asset.id,
    prompt="Give a short summary of this video and list the main events."
)

print("\nSUMMARY:\n")
print(result.data)