use dozer_types::{models::config::Config, models::sink::SinkConfig, serde_json, serde_yaml};

fn sample_config_path() -> &'static str {
    concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../samples/credit-card-recommender/dozer/credit-card-recommendation.yaml"
    )
}

fn sample_seed_path() -> &'static str {
    concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../samples/credit-card-recommender/dozer/seed.sql"
    )
}

fn sample_catalog_path() -> &'static str {
    concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/../samples/credit-card-recommender/langchain/product_catalog.json"
    )
}

#[test]
fn credit_card_recommender_config_parses() {
    let yaml = std::fs::read_to_string(sample_config_path()).expect("sample config should exist");
    let config = serde_yaml::from_str::<Config>(&yaml).expect("sample config should parse");

    assert_eq!(config.app_name, "credit-card-recommender");
    assert_eq!(config.connections.len(), 1);
    assert_eq!(config.sources.len(), 2);
    assert_eq!(config.sinks.len(), 2);
    assert!(config
        .sql
        .as_ref()
        .expect("sql should exist")
        .contains("left join"));

    assert!(matches!(config.sinks[0].config, SinkConfig::Dummy(_)));
    assert!(matches!(config.sinks[1].config, SinkConfig::Dummy(_)));
}

#[test]
fn credit_card_seed_matches_sample_shape() {
    let seed_sql = std::fs::read_to_string(sample_seed_path()).expect("sample seed should exist");

    assert!(seed_sql.contains("create table customer_profiles"));
    assert!(seed_sql.contains("create table card_transactions"));
    assert!(seed_sql.contains("Amina Khan"));
    assert!(seed_sql.contains("Emirates Skywards"));
}

#[test]
fn product_catalog_is_valid_json() {
    let catalog =
        std::fs::read_to_string(sample_catalog_path()).expect("sample catalog should exist");
    let parsed: serde_json::Value = serde_json::from_str(&catalog).expect("catalog should parse");

    let items = parsed.as_array().expect("catalog should be an array");
    assert_eq!(items.len(), 3);
    assert!(items
        .iter()
        .any(|item| item["name"] == serde_json::Value::String("Travel Plus".to_string())));
}
