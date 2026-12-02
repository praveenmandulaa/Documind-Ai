"""DocuMind AI V4.4.1 evaluation runner reliability patch."""

import argparse
import json
import os
import time


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset")
    parser.add_argument("--allow-cloud", action="store_true")
    parser.add_argument(
        "--provider",
        choices=["gemini", "openai"],
        default="gemini",
    )
    parser.add_argument("--trace", action="store_true")
    parser.add_argument(
        "--output",
        default="evaluation-results.json",
    )
    args = parser.parse_args()

    if not args.allow_cloud:
        parser.error("Cloud evaluation requires --allow-cloud")

    if args.trace and not os.getenv("LANGSMITH_API_KEY"):
        parser.error("LANGSMITH_API_KEY is required")

    # Avoid conflicts with RAGAS internal callback tracing.
    os.environ["LANGSMITH_TRACING"] = "false"
    os.environ["LANGCHAIN_TRACING_V2"] = "false"

    from ragas import EvaluationDataset, evaluate
    from ragas.metrics import (
        Faithfulness,
        ResponseRelevancy,
        LLMContextPrecisionWithReference,
        LLMContextRecall,
    )
    from ragas.run_config import RunConfig
    from ragas.llms import LangchainLLMWrapper
    from ragas.embeddings import LangchainEmbeddingsWrapper
    from langchain_core.embeddings import Embeddings
    from sentence_transformers import SentenceTransformer

    class LocalEmbeddings(Embeddings):
        def __init__(self):
            self.model = SentenceTransformer(
                "sentence-transformers/all-MiniLM-L6-v2",
                device="cpu",
            )

        def embed_documents(self, texts):
            return self.model.encode(
                texts,
                normalize_embeddings=True,
            ).tolist()

        def embed_query(self, text):
            return self.embed_documents([text])[0]

    if args.provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")

        if not key:
            parser.error("GEMINI_API_KEY is required")

        model = os.getenv("EVAL_MODEL", "gemini-3.1-flash-lite")

        llm = ChatGoogleGenerativeAI(
            model=model,
            google_api_key=key,
            temperature=0,
            max_retries=2,
            timeout=120,
        )
    else:
        from langchain_openai import ChatOpenAI

        model = os.getenv("EVAL_MODEL", "gpt-4o-mini")

        llm = ChatOpenAI(
            model=model,
            temperature=0,
            timeout=120,
        )

    with open(args.dataset, encoding="utf-8") as file:
        rows = json.load(file)

    if not isinstance(rows, list) or not 1 <= len(rows) <= 50:
        parser.error("Dataset must contain 1-50 samples")

    fields = {
        "user_input",
        "response",
        "retrieved_contexts",
        "reference",
    }

    dataset = EvaluationDataset.from_list([
        {key: value for key, value in row.items() if key in fields}
        for row in rows
    ])

    metrics = [
        Faithfulness(),
        ResponseRelevancy(),
        LLMContextPrecisionWithReference(),
        LLMContextRecall(),
    ]

    config = RunConfig(
        timeout=300,
        max_retries=2,
        max_wait=30,
        max_workers=1,
    )

    embeddings = LocalEmbeddings()

    print("Provider:", args.provider)
    print("Model:", model)
    print("Samples:", len(rows))
    print("Evaluation timeout: 300 seconds per job")
    print("Evaluation workers: 1")

    started = time.perf_counter()

    result = evaluate(
        dataset=dataset,
        metrics=metrics,
        llm=LangchainLLMWrapper(llm),
        embeddings=LangchainEmbeddingsWrapper(embeddings),
        run_config=config,
        raise_exceptions=False,
    )

    duration = round(time.perf_counter() - started, 2)

    frame = result.to_pandas()
    frame.to_json(args.output, orient="records", indent=2)

    print("Evaluation results saved:", args.output)
    print("Evaluation duration:", duration, "seconds")

    metric_names = [metric.name for metric in metrics]

    summary = {}

    for name in metric_names:
        if name in frame.columns:
            valid = frame[name].dropna()

            summary[name] = {
                "mean": float(valid.mean()) if len(valid) else None,
                "successful": int(len(valid)),
                "failed": int(len(frame) - len(valid)),
            }

    print(json.dumps(summary, indent=2))

    if args.trace:
        from langsmith import Client, traceable

        os.environ["LANGSMITH_TRACING"] = "true"
        os.environ["LANGCHAIN_TRACING_V2"] = "true"

        client = Client()

        @traceable(
            name="documind-ragas-evaluation-summary",
            client=client,
        )
        def publish_summary():
            return {
                "provider": args.provider,
                "model": model,
                "samples": len(rows),
                "duration_seconds": duration,
                "metrics": summary,
            }

        try:
            publish_summary()
            client.flush()
            print("LangSmith summary submission attempted.")
            print("Verify the trace in your dashboard.")
        except Exception as exc:
            print("LangSmith submission failed:", type(exc).__name__)
            print("Local evaluation results remain saved.")


if __name__ == "__main__":
    main()
