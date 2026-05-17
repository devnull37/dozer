drop table if exists card_transactions;
drop table if exists customer_profiles;

create table customer_profiles (
    customer_id integer primary key,
    full_name text not null,
    income_band text not null,
    city text not null,
    current_card text not null,
    credit_limit integer not null
);

create table card_transactions (
    transaction_id integer primary key,
    customer_id integer not null references customer_profiles(customer_id),
    merchant text not null,
    category text not null,
    amount_cents integer not null,
    transaction_ts timestamptz not null
);

insert into customer_profiles (
    customer_id, full_name, income_band, city, current_card, credit_limit
) values
    (101, 'Amina Khan', 'Premium', 'Dubai', 'Basic Cashback', 250000),
    (102, 'Omar Saeed', 'Mass Market', 'Abu Dhabi', 'Travel Starter', 90000),
    (103, 'Sara Nasser', 'Affluent', 'Sharjah', 'Everyday Points', 180000);

insert into card_transactions (
    transaction_id, customer_id, merchant, category, amount_cents, transaction_ts
) values
    (1001, 101, 'DXB Duty Free', 'travel', 42000, '2026-05-10T08:30:00Z'),
    (1002, 101, 'Emirates Skywards', 'travel', 83000, '2026-05-12T13:05:00Z'),
    (1003, 101, 'Careem', 'transport', 6300, '2026-05-13T09:20:00Z'),
    (1004, 102, 'Noon', 'shopping', 15400, '2026-05-09T17:10:00Z'),
    (1005, 102, 'Talabat', 'dining', 22100, '2026-05-12T20:40:00Z'),
    (1006, 103, 'Jumeirah Spa', 'lifestyle', 48500, '2026-05-14T15:15:00Z');
