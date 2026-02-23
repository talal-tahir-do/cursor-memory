"""
cursor-memory benchmark

Measures FTS5 search performance and accuracy at scale.
Uses a temporary database -- does not touch your real memories.

Usage:
    uv run benchmark.py
"""

import sqlite3
import os
import time
import random
import tempfile
import platform
import statistics

TECHS = [
    "PostgreSQL", "MySQL", "Redis", "MongoDB", "Elasticsearch", "DynamoDB",
    "SQLite", "Kafka", "RabbitMQ", "SQS", "SNS", "Kinesis", "Pulsar",
    "React", "Vue", "Angular", "Svelte", "Next.js", "Nuxt", "Remix",
    "Django", "Flask", "FastAPI", "Express", "NestJS", "Spring Boot",
    "Docker", "Kubernetes", "Terraform", "Ansible", "Pulumi", "Helm",
    "GraphQL", "REST", "gRPC", "WebSocket", "SSE", "Protobuf",
    "TypeScript", "Python", "Go", "Rust", "Java", "C#", "Ruby",
    "Nginx", "Caddy", "HAProxy", "Envoy", "Traefik", "Apache",
    "S3", "CloudFront", "Lambda", "ECS", "Fargate", "EC2",
    "GitHub Actions", "GitLab CI", "Jenkins", "CircleCI", "ArgoCD",
]

PURPOSES = [
    "authentication", "caching", "logging", "monitoring", "alerting",
    "search", "analytics", "messaging", "file storage", "deployment",
    "rate limiting", "session management", "background jobs", "email delivery",
    "payment processing", "user management", "API gateway", "load balancing",
    "database migrations", "feature flags", "A/B testing", "metrics collection",
]

REASONS = [
    "better performance under load", "simpler operational model",
    "lower cost at our scale", "better community support",
    "native integration with our stack", "stronger consistency guarantees",
    "easier horizontal scaling", "better developer experience",
    "compliance requirements", "existing team expertise",
]

PROJECTS = [
    "backend", "frontend", "mobile-app", "data-pipeline", "auth-service",
    "billing", "notifications", "admin-panel", "api-gateway", "scheduler",
    "analytics-engine", "search-service", "media-service", "user-service",
]

PATTERNS = [
    "repository", "factory", "observer", "strategy", "decorator",
    "singleton", "adapter", "middleware", "pub-sub", "CQRS",
    "event sourcing", "circuit breaker", "retry with backoff", "bulkhead",
]

FILES = [
    "src/auth/service.ts", "app/models/user.py", "pkg/api/handler.go",
    "lib/cache/redis.rb", "internal/db/migrations.go", "src/utils/crypto.ts",
    "app/jobs/sync_worker.py", "services/billing/stripe.ts",
]

COMPONENTS = [
    "AuthController", "UserRepository", "PaymentService", "CacheManager",
    "QueueWorker", "NotificationHandler", "SearchIndex", "RateLimiter",
]

PREFERENCES = [
    "tabs over spaces", "single quotes", "trailing commas", "no semicolons",
    "functional components", "composition over inheritance",
    "explicit error handling", "small focused commits",
    "conventional commits", "trunk-based development",
]


def pick(*choices):
    return random.choice(choices) if len(choices) > 1 else random.choice(choices[0])


def generate_memory():
    category = pick("decision", "bug_fix", "preference", "pattern", "context")
    tags = ",".join(random.sample(PROJECTS, k=random.randint(1, 3)))

    if category == "decision":
        a, b = random.sample(TECHS, 2)
        content = f"We chose {a} over {b} for {pick(PURPOSES)} because {pick(REASONS)}"
    elif category == "bug_fix":
        content = (
            f"Root cause: {pick(COMPONENTS)} had a race condition in {pick(PURPOSES)}. "
            f"Fixed by adding a mutex in {pick(FILES)}"
        )
    elif category == "preference":
        content = f"User prefers {pick(PREFERENCES)} for {pick(PROJECTS)} development"
    elif category == "pattern":
        content = f"In {pick(PROJECTS)}, {pick(COMPONENTS)} follows the {pick(PATTERNS)} pattern"
    else:
        content = (
            f"{pick(PROJECTS)} uses {pick(TECHS)} for {pick(PURPOSES)}. "
            f"Deployed on {pick(TECHS)} with {pick(TECHS)} for observability"
        )

    return content, category, tags


ACCURACY_MEMORIES = [
    ("We chose PostgreSQL over MySQL for the analytics service because of better JSON support", "decision", "analytics"),
    ("Root cause: Redis connection pool exhaustion under high load. Fixed by increasing max connections from 10 to 50", "bug_fix", "backend"),
    ("User prefers conventional commits for all repositories", "preference", "workflow"),
    ("The payment service uses Stripe webhooks for async payment confirmation", "context", "billing"),
    ("In auth-service, TokenValidator follows the chain of responsibility pattern", "pattern", "auth-service"),
    ("We chose Kubernetes over ECS for container orchestration because of multi-cloud portability", "decision", "infrastructure"),
    ("Root cause: Memory leak in NotificationHandler caused by unclosed WebSocket connections", "bug_fix", "notifications"),
    ("User prefers TypeScript over JavaScript for all new projects", "preference", "frontend"),
    ("The search service uses Elasticsearch with custom analyzers for fuzzy matching", "context", "search"),
    ("We chose SQS over RabbitMQ for message queuing because of lower operational overhead", "decision", "backend"),
    ("Root cause: Race condition in UserRepository when concurrent updates hit the same row", "bug_fix", "user-service"),
    ("User prefers small focused commits over large feature branches", "preference", "workflow"),
    ("The API gateway uses rate limiting with a sliding window algorithm", "context", "api-gateway"),
    ("In billing, InvoiceGenerator follows the builder pattern for complex invoice creation", "pattern", "billing"),
    ("We chose GraphQL over REST for the mobile API because of reduced over-fetching", "decision", "mobile-app"),
    ("Root cause: DNS resolution timeout causing intermittent 504 errors on external API calls", "bug_fix", "api-gateway"),
    ("The data pipeline uses Kafka for event streaming with exactly-once semantics", "context", "data-pipeline"),
    ("We chose Redis over Memcached for caching because of data structure support", "decision", "backend"),
    ("User prefers composition over inheritance in all service designs", "preference", "architecture"),
    ("In scheduler, CronManager follows the observer pattern to notify dependent jobs", "pattern", "scheduler"),
]

ACCURACY_QUERIES = [
    # Exact keyword matches -- should find the right memory
    ("PostgreSQL analytics", 0, "exact"),
    ("Redis connection pool", 1, "exact"),
    ("conventional commits", 2, "exact"),
    ("Stripe webhooks payment", 3, "exact"),
    ("TokenValidator chain", 4, "exact"),
    ("Kubernetes ECS container", 5, "exact"),
    ("WebSocket memory leak", 6, "exact"),
    ("TypeScript JavaScript", 7, "exact"),
    # Partial keyword matches -- should still find it
    ("Elasticsearch fuzzy", 8, "partial"),
    ("SQS RabbitMQ", 9, "partial"),
    ("race condition UserRepository", 10, "partial"),
    ("small commits", 11, "partial"),
    ("rate limiting sliding window", 12, "partial"),
    ("InvoiceGenerator builder", 13, "partial"),
    # Paraphrased queries -- no direct keyword overlap, FTS5 weakness
    ("database choice for reports", 0, "paraphrased"),
    ("connection exhaustion fix", 1, "paraphrased"),
    ("git message format preference", 2, "paraphrased"),
    ("async payment handling", 3, "paraphrased"),
    # Unrelated -- should return nothing from the accuracy set
    ("terraform module versioning", -1, "unrelated"),
    ("nginx reverse proxy config", -1, "unrelated"),
]


def create_db(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript("""
        CREATE TABLE memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            category TEXT DEFAULT 'context',
            tags TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE VIRTUAL TABLE memories_fts USING fts5(
            content, tags, content=memories, content_rowid=id
        );
        CREATE TRIGGER memories_ai AFTER INSERT ON memories BEGIN
            INSERT INTO memories_fts(rowid, content, tags)
            VALUES (new.id, new.content, new.tags);
        END;
        CREATE TRIGGER memories_ad AFTER DELETE ON memories BEGIN
            INSERT INTO memories_fts(memories_fts, rowid, content, tags)
            VALUES('delete', old.id, old.content, old.tags);
        END;
    """)
    return db


def seed_db(db, count):
    rows = [generate_memory() for _ in range(count)]
    db.executemany(
        "INSERT INTO memories (content, category, tags) VALUES (?, ?, ?)", rows
    )
    db.commit()


def fts_search(db, query, limit=10):
    safe_query = " ".join(f'"{w}"' for w in query.split() if w)
    return db.execute(
        "SELECT m.id, m.content FROM memories_fts fts "
        "JOIN memories m ON m.id = fts.rowid "
        "WHERE memories_fts MATCH ? ORDER BY rank LIMIT ?",
        (safe_query, limit),
    ).fetchall()


def generate_queries(db, count=100):
    rows = db.execute(
        "SELECT content FROM memories ORDER BY RANDOM() LIMIT ?", (count,)
    ).fetchall()
    queries = []
    for row in rows:
        words = row["content"].split()
        pick_count = min(3, len(words))
        queries.append(" ".join(random.sample(words, pick_count)))
    return queries


def percentile(data, p):
    k = (len(data) - 1) * (p / 100)
    f = int(k)
    c = f + 1
    if c >= len(data):
        return data[f]
    return data[f] + (k - f) * (data[c] - data[f])


def bench_scale(scale):
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    try:
        db = create_db(db_path)

        # Insert benchmark
        start = time.perf_counter()
        seed_db(db, scale)
        insert_total = time.perf_counter() - start
        insert_avg = insert_total / scale * 1000

        db_size = os.path.getsize(db_path) / (1024 * 1024)

        # Generate queries from actual data
        queries = generate_queries(db, 100)

        # Search benchmark
        times = []
        for q in queries:
            start = time.perf_counter()
            fts_search(db, q)
            elapsed = (time.perf_counter() - start) * 1000
            times.append(elapsed)

        times.sort()
        result = {
            "scale": scale,
            "insert_avg_ms": round(insert_avg, 3),
            "insert_total_s": round(insert_total, 2),
            "db_size_mb": round(db_size, 1),
            "search_avg_ms": round(statistics.mean(times), 3),
            "search_p50_ms": round(percentile(times, 50), 3),
            "search_p95_ms": round(percentile(times, 95), 3),
            "search_p99_ms": round(percentile(times, 99), 3),
        }

        db.close()
        return result
    finally:
        os.unlink(db_path)
        wal = db_path + "-wal"
        shm = db_path + "-shm"
        if os.path.exists(wal):
            os.unlink(wal)
        if os.path.exists(shm):
            os.unlink(shm)


def bench_accuracy():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    try:
        db = create_db(db_path)

        # Insert the known accuracy memories
        accuracy_ids = []
        for content, category, tags in ACCURACY_MEMORIES:
            cursor = db.execute(
                "INSERT INTO memories (content, category, tags) VALUES (?, ?, ?)",
                (content, category, tags),
            )
            accuracy_ids.append(cursor.lastrowid)
        db.commit()

        # Also add noise so the index is realistic
        seed_db(db, 1000)

        results = {"exact": [], "partial": [], "paraphrased": [], "unrelated": []}

        for query, expected_idx, query_type in ACCURACY_QUERIES:
            rows = fts_search(db, query, limit=5)
            found_ids = [row["id"] for row in rows]

            if expected_idx == -1:
                # Unrelated: success if none of the accuracy IDs appear
                hit = not any(aid in found_ids for aid in accuracy_ids)
            else:
                expected_id = accuracy_ids[expected_idx]
                hit = expected_id in found_ids

            results[query_type].append(hit)

        db.close()

        summary = {}
        for qtype, hits in results.items():
            total = len(hits)
            matched = sum(hits)
            summary[qtype] = {
                "total": total,
                "matched": matched,
                "accuracy_pct": round(matched / total * 100) if total else 0,
            }

        return summary
    finally:
        os.unlink(db_path)
        wal = db_path + "-wal"
        shm = db_path + "-shm"
        if os.path.exists(wal):
            os.unlink(wal)
        if os.path.exists(shm):
            os.unlink(shm)


def format_report(scale_results, accuracy_results):
    lines = []
    lines.append("cursor-memory benchmark")
    lines.append("=" * 60)
    lines.append("")

    # System info
    lines.append(f"System: {platform.machine()}, Python {platform.python_version()}, SQLite {sqlite3.sqlite_version}")
    lines.append("")

    # Response time table
    lines.append("Response Time (FTS5 search, 100 queries per scale)")
    lines.append("")
    lines.append(f"  {'Scale':<12} {'Avg':>8} {'P50':>8} {'P95':>8} {'P99':>8}")
    for r in scale_results:
        label = f"{r['scale'] // 1000}K"
        lines.append(
            f"  {label:<12} {r['search_avg_ms']:>7.2f}ms {r['search_p50_ms']:>7.2f}ms "
            f"{r['search_p95_ms']:>7.2f}ms {r['search_p99_ms']:>7.2f}ms"
        )

    lines.append("")
    lines.append("Insert Time")
    lines.append("")
    lines.append(f"  {'Scale':<12} {'Avg/insert':>12} {'Total':>10} {'DB Size':>10}")
    for r in scale_results:
        label = f"{r['scale'] // 1000}K"
        lines.append(
            f"  {label:<12} {r['insert_avg_ms']:>11.2f}ms {r['insert_total_s']:>9.2f}s "
            f"{r['db_size_mb']:>8.1f} MB"
        )

    lines.append("")
    lines.append("Search Accuracy (20 known memories, 20 queries)")
    lines.append("")
    lines.append(f"  {'Query Type':<20} {'Matched':>10} {'Total':>8} {'Accuracy':>10}")
    for qtype in ["exact", "partial", "paraphrased", "unrelated"]:
        r = accuracy_results[qtype]
        label = qtype.capitalize()
        if qtype == "unrelated":
            label += " (correct 0)"
        lines.append(
            f"  {label:<20} {r['matched']:>10} {r['total']:>8} {r['accuracy_pct']:>9}%"
        )

    lines.append("")
    lines.append("Notes:")
    lines.append("  - Paraphrased queries (no keyword overlap) are the expected weakness")
    lines.append("    of FTS5 vs semantic search. Cursor's agent compensates by formulating")
    lines.append("    queries with good keyword coverage from conversation context.")
    lines.append("  - 'Unrelated (correct 0)' means the query correctly returned no results")
    lines.append("    from the known test set.")

    return "\n".join(lines)


if __name__ == "__main__":
    print("Running cursor-memory benchmark...")
    print("")

    scales = [1_000, 10_000, 100_000]
    scale_results = []
    for s in scales:
        label = f"{s // 1000}K"
        print(f"  Benchmarking {label} memories...", end=" ", flush=True)
        result = bench_scale(s)
        print(f"done (search avg: {result['search_avg_ms']:.2f}ms)")
        scale_results.append(result)

    print("  Benchmarking search accuracy...", end=" ", flush=True)
    accuracy_results = bench_accuracy()
    print("done")

    print("")

    report = format_report(scale_results, accuracy_results)
    print(report)

    results_path = os.path.join(os.path.dirname(__file__), "benchmark-results.md")
    with open(results_path, "w") as f:
        f.write("```\n")
        f.write(report)
        f.write("\n```\n")
    print("")
    print(f"Results saved to {results_path}")
