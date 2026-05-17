# Dozer + LangChain credit card recommender

This sample shows how to use Dozer as the live customer profile layer, keep raw transaction data in sync from Postgres, and feed both outputs into a LangChain app backed by a vector database.

The flow is:

1. Postgres stores customer profiles and card transactions.
2. Dozer reads both tables.
3. Dozer exposes two live outputs:
   - `customer_profile_enriched` for the joined profile and spend summary.
   - `recent_transactions` for the raw transaction feed.
4. The LangChain app loads credit card product cards into Chroma and asks the LLM to recommend the best fit for a customer.

## Files

- `docker-compose.yml` starts the sample Postgres database.
- `dozer/credit-card-recommendation.yaml` is the Dozer config.
- `dozer/seed.sql` creates and seeds the source tables.
- `langchain/app.py` runs the recommendation flow.
- `langchain/product_catalog.json` is the vector-store corpus.
- `langchain/requirements.txt` lists the Python dependencies.

## Run it

1. Start Postgres:

```bash
docker compose up -d
```

2. Start Dozer from the repo root:

```bash
cargo run -p dozer-cli -- run -c samples/credit-card-recommender/dozer/credit-card-recommendation.yaml
```

3. Install the Python dependencies:

```bash
python -m venv .venv
.venv\\Scripts\\pip install -r samples/credit-card-recommender/langchain/requirements.txt
```

4. Set your model key and run the recommender:

```bash
set OPENAI_API_KEY=...
set DOZER_PROFILE_URL=http://localhost:8080/customer_profile_enriched
set DOZER_TRANSACTIONS_URL=http://localhost:8080/recent_transactions
python samples/credit-card-recommender/langchain/app.py --customer-id 101
```

The app prints the customer snapshot, the transaction summary, and the recommended product.
