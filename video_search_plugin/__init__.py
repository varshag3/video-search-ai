import os
import fiftyone as fo
import fiftyone.operators as foo
from twelvelabs import TwelveLabs
from dotenv import load_dotenv

load_dotenv()

class VideoSummaryOperator(foo.Operator):

    @property
    def config(self):
        return foo.OperatorConfig(
            name="video_summary_operator",
            label="Generate Video Summary (TwelveLabs)",
            dynamic=True,
        )

    def execute(self, ctx):
        sample = ctx.dataset[ctx.view._ids[0]]

        api_key = os.getenv("TWELVELABS_API_KEY")
        client = TwelveLabs(api_key=api_key)

        filepath = sample.filepath

        # Create index (simple version)
        index = client.indexes.create(
            index_name="plugin-index",
            models=[
                {"model_name": "marengo3.0", "model_options": ["visual", "audio"]},
                {"model_name": "pegasus1.2", "model_options": ["visual", "audio"]},
            ],
        )

        # Upload video
        with open(filepath, "rb") as f:
            asset = client.assets.create(method="direct", file=f)

        # Index video
        indexed = client.indexes.indexed_assets.create(
            index_id=index.id,
            asset_id=asset.id,
        )

        # Wait until ready
        while True:
            indexed = client.indexes.indexed_assets.retrieve(
                index_id=index.id,
                indexed_asset_id=indexed.id,
            )
            if indexed.status == "ready":
                break

        # Generate summary
        result = client.analyze(
            video_id=indexed.id,
            prompt="Give a short summary of this video."
        )

        # Save into FiftyOne
        sample["summary"] = result.data
        sample.save()

        return {"summary": result.data}


def register(p):
    p.register(VideoSummaryOperator)