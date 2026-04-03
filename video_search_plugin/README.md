# Video Search Plugin (FiftyOne + TwelveLabs)

## Overview

This plugin enables natural language video understanding inside FiftyOne using TwelveLabs APIs.

It allows users to:
- Generate summaries for videos
- Understand video content using AI
- Attach results directly to dataset samples

## Problem

Videos are difficult to search. Users must manually watch or scrub through content to find relevant moments.

## Solution

This plugin uses TwelveLabs Pegasus to:
- Analyze video content
- Generate summaries
- Store results in FiftyOne for dataset-level exploration

## How it works

1. User selects a video in FiftyOne
2. Runs the operator
3. Video is sent to TwelveLabs
4. Summary is generated
5. Summary is saved in the dataset

## Tech Stack

- FiftyOne (dataset + visualization)
- TwelveLabs (video understanding)
- Pegasus (summarization + temporal reasoning)

## How to run

```bash
pip install fiftyone twelvelabs python-dotenv