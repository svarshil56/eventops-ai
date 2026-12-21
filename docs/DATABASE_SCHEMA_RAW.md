# Inspected Database Schema Snapshot

> Historical schema metadata dump; it is not refreshed automatically or a live database view. Re-run `scripts/database/inspect_schema.py` after schema changes. This file lists column names/types, including names of PII-bearing columns, but contains no participant field values.

Total tables/views discovered: **34**

## `public.accommodation_bookings` (BASE TABLE)

- **Primary Key:** `booking_id`
- **Foreign Keys:**
  - `user_id` -> `public.users.user_id` (`accommodation_bookings_user_id_fkey`)
  - `verified_by` -> `public.users.user_id` (`accommodation_bookings_verified_by_fkey`)

| Column | Type | Nullable | Default |
|---|---|---|---|
| `booking_id` | `bigint` | NO | — |
| `user_id` | `uuid` | NO | — |
| `check_in` | `date` | YES | — |
| `check_out` | `date` | YES | — |
| `nights` | `integer` | NO | — |
| `amount` | `numeric` | NO | — |
| `payment_status` | `USER-DEFINED` | NO | `'pending'::payment_status` |
| `transaction_reference` | `character varying` | YES | — |
| `admin_notes` | `jsonb` | YES | — |
| `rejection_reason` | `text` | YES | — |
| `verified_at` | `timestamp with time zone` | YES | — |
| `verified_by` | `uuid` | YES | — |
| `created_at` | `timestamp with time zone` | NO | `now()` |
| `updated_at` | `timestamp with time zone` | NO | `now()` |
| `room_number` | `text` | YES | — |

**Indexes:**
- `accommodation_bookings_pkey`: `CREATE UNIQUE INDEX accommodation_bookings_pkey ON public.accommodation_bookings USING btree (booking_id)`
- `accommodation_bookings_transaction_reference_key`: `CREATE UNIQUE INDEX accommodation_bookings_transaction_reference_key ON public.accommodation_bookings USING btree (transaction_reference)`

## `public.app_settings` (BASE TABLE)

- **Primary Key:** `key`

| Column | Type | Nullable | Default |
|---|---|---|---|
| `key` | `text` | NO | — |
| `value` | `text` | YES | — |
| `updated_at` | `timestamp with time zone` | NO | `now()` |

**Indexes:**
- `app_settings_pkey`: `CREATE UNIQUE INDEX app_settings_pkey ON public.app_settings USING btree (key)`

## `public.artist` (BASE TABLE)

- **Primary Key:** `id`
- **Foreign Keys:**
  - `concert_id` -> `public.concert.id` (`artist_concert_id_fkey`)
  - `inserted_by` -> `public.users.user_id` (`artist_inserted_by_fkey`)

| Column | Type | Nullable | Default |
|---|---|---|---|
| `id` | `bigint` | NO | — |
| `name` | `character varying` | NO | — |
| `concert_id` | `bigint` | YES | — |
| `genre` | `character varying` | YES | — |
| `reveal_date` | `date` | YES | — |
| `artist_image_url` | `text` | YES | — |
| `bio` | `text` | YES | — |
| `inserted_by` | `uuid` | YES | — |
| `inserted_at` | `timestamp with time zone` | NO | `now()` |

**Indexes:**
- `artist_pkey`: `CREATE UNIQUE INDEX artist_pkey ON public.artist USING btree (id)`

## `public.audit_logs` (BASE TABLE)

- **Primary Key:** `id`
- **Foreign Keys:**
  - `user_id` -> `public.users.user_id` (`audit_logs_user_id_fkey`)

| Column | Type | Nullable | Default |
|---|---|---|---|
| `id` | `uuid` | NO | `gen_random_uuid()` |
| `user_id` | `uuid` | YES | — |
| `action` | `character varying` | NO | — |
| `entity_type` | `character varying` | NO | — |
| `entity_id` | `character varying` | NO | — |
| `details` | `jsonb` | YES | — |
| `ip_address` | `character varying` | YES | — |
| `created_at` | `timestamp with time zone` | NO | `now()` |

**Indexes:**
- `audit_logs_pkey`: `CREATE UNIQUE INDEX audit_logs_pkey ON public.audit_logs USING btree (id)`

## `public.concert` (BASE TABLE)

- **Primary Key:** `id`

| Column | Type | Nullable | Default |
|---|---|---|---|
| `id` | `bigint` | NO | — |
| `concert_name` | `character varying` | NO | — |
| `concert_date` | `timestamp with time zone` | YES | — |
| `venue` | `character varying` | YES | — |
| `metadata` | `jsonb` | YES | — |
| `created_at` | `timestamp with time zone` | NO | `now()` |
| `updated_at` | `timestamp with time zone` | NO | `now()` |

**Indexes:**
- `concert_pkey`: `CREATE UNIQUE INDEX concert_pkey ON public.concert USING btree (id)`

## `public.event` (BASE TABLE)

- **Primary Key:** `event_id`
- **Foreign Keys:**
  - `category_id` -> `public.event_category.category_id` (`event_category_id_fkey`)

| Column | Type | Nullable | Default |
|---|---|---|---|
| `event_id` | `bigint` | NO | — |
| `event_name` | `character varying` | NO | — |
| `category_id` | `bigint` | YES | — |
| `event_date` | `timestamp with time zone` | NO | — |
| `venue` | `text` | YES | — |
| `description` | `text` | YES | — |
| `rulebook` | `text` | YES | — |
| `event_picture` | `text` | YES | — |
| `event_start_at` | `timestamp with time zone` | YES | — |
| `event_end_at` | `timestamp with time zone` | YES | — |
| `is_registration_open` | `boolean` | NO | `true` |
| `is_dau_free` | `boolean` | NO | `false` |
| `is_team_paid_event` | `boolean` | NO | `false` |
| `free_gold_passes` | `integer` | NO | `0` |
| `custom_config` | `jsonb` | YES | — |
| `is_deleted` | `boolean` | NO | `false` |
| `deleted_at` | `timestamp with time zone` | YES | — |
| `created_at` | `timestamp with time zone` | NO | `now()` |
| `updated_at` | `timestamp with time zone` | NO | `now()` |
| `is_covered_by_pass` | `boolean` | NO | `true` |

**Indexes:**
- `event_pkey`: `CREATE UNIQUE INDEX event_pkey ON public.event USING btree (event_id)`
- `idx_active_team_events`: `CREATE INDEX idx_active_team_events ON public.event USING btree (event_date) WHERE ((is_registration_open = true) AND (is_deleted = false))`
- `idx_event_active`: `CREATE INDEX idx_event_active ON public.event USING btree (event_date) WHERE (is_registration_open = true)`

## `public.event_category` (BASE TABLE)

- **Primary Key:** `category_id`

| Column | Type | Nullable | Default |
|---|---|---|---|
| `category_id` | `bigint` | NO | — |
| `category_name` | `character varying` | NO | — |
| `description` | `text` | YES | — |
| `category_image` | `text` | YES | — |
| `created_at` | `timestamp with time zone` | NO | `now()` |
| `updated_at` | `timestamp with time zone` | NO | `now()` |

**Indexes:**
- `event_category_pkey`: `CREATE UNIQUE INDEX event_category_pkey ON public.event_category USING btree (category_id)`

## `public.event_fee` (BASE TABLE)

- **Primary Key:** `fee_id`, `event_id`
- **Foreign Keys:**
  - `event_id` -> `public.event.event_id` (`event_fee_event_id_fkey`)
  - `fee_id` -> `public.fee.fee_id` (`event_fee_fee_id_fkey`)

| Column | Type | Nullable | Default |
|---|---|---|---|
| `event_id` | `bigint` | NO | — |
| `fee_id` | `bigint` | NO | — |
| `is_registration_open` | `boolean` | NO | `true` |

**Indexes:**
- `event_fee_pkey`: `CREATE UNIQUE INDEX event_fee_pkey ON public.event_fee USING btree (event_id, fee_id)`

## `public.event_registrations` (BASE TABLE)

- **Primary Key:** `registration_id`
- **Foreign Keys:**
  - `event_id` -> `public.event.event_id` (`event_registrations_event_id_fkey`)
  - `fee_id` -> `public.fee.fee_id` (`event_registrations_fee_id_fkey`)
  - `registered_by_user_id` -> `public.users.user_id` (`event_registrations_registered_by_user_id_fkey`)

| Column | Type | Nullable | Default |
|---|---|---|---|
| `registration_id` | `bigint` | NO | — |
| `event_id` | `bigint` | YES | — |
| `fee_id` | `bigint` | YES | — |
| `registered_by_user_id` | `uuid` | YES | — |
| `registration_date` | `timestamp with time zone` | NO | `now()` |
| `participant_name` | `character varying` | YES | — |
| `participant_email` | `text` | YES | — |
| `participant_phone` | `character varying` | YES | — |
| `participant_college` | `character varying` | YES | — |
| `import_batch` | `character varying` | YES | — |
| `registration_status` | `character varying` | NO | `'registered'::character varying` |
| `verification_status` | `USER-DEFINED` | NO | `'pending'::verification_status` |
| `coordinator_status` | `character varying` | NO | `'pending'::character varying` |
| `metadata` | `jsonb` | YES | — |
| `created_at` | `timestamp with time zone` | NO | `now()` |
| `updated_at` | `timestamp with time zone` | NO | `now()` |

**Indexes:**
- `event_registrations_pkey`: `CREATE UNIQUE INDEX event_registrations_pkey ON public.event_registrations USING btree (registration_id)`
- `idx_event_reg_verification`: `CREATE INDEX idx_event_reg_verification ON public.event_registrations USING btree (verification_status, registration_status)`
- `idx_event_registration_participant_contact`: `CREATE INDEX idx_event_registration_participant_contact ON public.event_registrations USING btree (participant_email, participant_phone)`
- `idx_event_registration_user_event`: `CREATE INDEX idx_event_registration_user_event ON public.event_registrations USING btree (registered_by_user_id, event_id)`
- `uq_event_registration_participant_email`: `CREATE UNIQUE INDEX uq_event_registration_participant_email ON public.event_registrations USING btree (event_id, participant_email) WHERE (participant_email IS NOT NULL)`

## `public.event_staff` (BASE TABLE)

- **Primary Key:** `id`
- **Foreign Keys:**
  - `event_id` -> `public.event.event_id` (`event_staff_event_id_fkey`)
  - `user_id` -> `public.users.user_id` (`event_staff_user_id_fkey`)

| Column | Type | Nullable | Default |
|---|---|---|---|
| `id` | `bigint` | NO | — |
| `event_id` | `bigint` | NO | — |
| `user_id` | `uuid` | YES | — |
| `staff_name` | `character varying` | NO | — |
| `email` | `text` | NO | — |
| `phone` | `character varying` | YES | — |
| `staff_role` | `character varying` | NO | — |
| `can_manage_participants` | `boolean` | NO | `false` |
| `can_verify_registrations` | `boolean` | NO | `false` |
| `can_manage_teams` | `boolean` | NO | `false` |
| `can_view_analytics` | `boolean` | NO | `false` |
| `is_active` | `boolean` | NO | `true` |
| `created_at` | `timestamp with time zone` | NO | `now()` |
| `updated_at` | `timestamp with time zone` | NO | `now()` |

**Indexes:**
- `event_staff_event_id_email_staff_role_key`: `CREATE UNIQUE INDEX event_staff_event_id_email_staff_role_key ON public.event_staff USING btree (event_id, email, staff_role)`
- `event_staff_pkey`: `CREATE UNIQUE INDEX event_staff_pkey ON public.event_staff USING btree (id)`
- `idx_event_staff_event_role`: `CREATE INDEX idx_event_staff_event_role ON public.event_staff USING btree (event_id, staff_role)`
- `idx_event_staff_user`: `CREATE INDEX idx_event_staff_user ON public.event_staff USING btree (user_id) WHERE (user_id IS NOT NULL)`

## `public.fee` (BASE TABLE)

- **Primary Key:** `fee_id`

| Column | Type | Nullable | Default |
|---|---|---|---|
| `fee_id` | `bigint` | NO | — |
| `participation_type` | `text` | NO | — |
| `price` | `numeric` | NO | — |
| `min_members` | `integer` | NO | `1` |
| `max_members` | `integer` | NO | `1` |
| `qr_code` | `text` | YES | — |
| `metadata` | `jsonb` | YES | — |
| `created_at` | `timestamp with time zone` | NO | `now()` |
| `updated_at` | `timestamp with time zone` | NO | `now()` |

**Indexes:**
- `fee_pkey`: `CREATE UNIQUE INDEX fee_pkey ON public.fee USING btree (fee_id)`

## `public.import_staging` (BASE TABLE)

- **Primary Key:** `id`

| Column | Type | Nullable | Default |
|---|---|---|---|
| `id` | `uuid` | NO | `gen_random_uuid()` |
| `import_batch` | `character varying` | NO | — |
| `raw_name` | `character varying` | NO | — |
| `raw_email` | `text` | NO | — |
| `raw_phone` | `character varying` | YES | — |
| `raw_college` | `character varying` | YES | — |
| `raw_role` | `USER-DEFINED` | NO | `'participant'::user_role` |
| `raw_pass_tier` | `character varying` | NO | — |
| `raw_notes` | `text` | YES | — |
| `status` | `character varying` | NO | `'pending'::character varying` |
| `error_msg` | `text` | YES | — |
| `processed_at` | `timestamp with time zone` | YES | — |
| `created_at` | `timestamp with time zone` | NO | `now()` |

**Indexes:**
- `idx_import_batch_status`: `CREATE INDEX idx_import_batch_status ON public.import_staging USING btree (import_batch, status)`
- `import_staging_pkey`: `CREATE UNIQUE INDEX import_staging_pkey ON public.import_staging USING btree (id)`

## `public.merchandise_management` (BASE TABLE)

- **Primary Key:** `product_id`
- **Foreign Keys:**
  - `created_by` -> `public.users.user_id` (`merchandise_management_created_by_fkey`)
  - `updated_by` -> `public.users.user_id` (`merchandise_management_updated_by_fkey`)

| Column | Type | Nullable | Default |
|---|---|---|---|
| `product_id` | `bigint` | NO | — |
| `product_name` | `character varying` | NO | — |
| `price` | `numeric` | YES | — |
| `available_sizes` | `jsonb` | YES | — |
| `product_image` | `jsonb` | YES | — |
| `description` | `text` | YES | — |
| `technical_specs` | `jsonb` | YES | — |
| `is_available` | `boolean` | NO | `true` |
| `created_by` | `uuid` | YES | — |
| `updated_by` | `uuid` | YES | — |
| `created_at` | `timestamp with time zone` | NO | `now()` |
| `updated_at` | `timestamp with time zone` | NO | `now()` |

**Indexes:**
- `merchandise_management_pkey`: `CREATE UNIQUE INDEX merchandise_management_pkey ON public.merchandise_management USING btree (product_id)`

## `public.merchandise_purchases` (BASE TABLE)

- **Primary Key:** `id`
- **Foreign Keys:**
  - `product_id` -> `public.merchandise_management.product_id` (`merchandise_purchases_product_id_fkey`)
  - `sold_by_user_id` -> `public.users.user_id` (`merchandise_purchases_sold_by_user_id_fkey`)
  - `user_id` -> `public.users.user_id` (`merchandise_purchases_user_id_fkey`)

| Column | Type | Nullable | Default |
|---|---|---|---|
| `id` | `uuid` | NO | `gen_random_uuid()` |
| `user_id` | `uuid` | NO | — |
| `product_id` | `bigint` | NO | — |
| `sold_price` | `numeric` | NO | — |
| `size` | `character varying` | NO | — |
| `quantity` | `integer` | NO | `1` |
| `allocation_source` | `character varying` | NO | `'pr_sale'::character varying` |
| `status` | `character varying` | NO | `'confirmed'::character varying` |
| `purchased_at` | `timestamp with time zone` | NO | `now()` |
| `created_at` | `timestamp with time zone` | NO | `now()` |
| `updated_at` | `timestamp with time zone` | NO | `now()` |
| `sold_by_user_id` | `uuid` | YES | — |

**Indexes:**
- `merchandise_purchases_pkey`: `CREATE UNIQUE INDEX merchandise_purchases_pkey ON public.merchandise_purchases USING btree (id)`

## `public.pass_purchases` (BASE TABLE)

- **Primary Key:** `id`
- **Foreign Keys:**
  - `pass_id` -> `public.passes.id` (`pass_purchases_pass_id_fkey`)
  - `sold_by_user_id` -> `public.users.user_id` (`pass_purchases_sold_by_user_id_users_user_id_fk`)
  - `source_event_id` -> `public.event.event_id` (`pass_purchases_source_event_id_fkey`)
  - `source_team_id` -> `public.team.team_id` (`pass_purchases_source_team_id_fkey`)
  - `user_id` -> `public.users.user_id` (`pass_purchases_user_id_fkey`)

| Column | Type | Nullable | Default |
|---|---|---|---|
| `id` | `uuid` | NO | `gen_random_uuid()` |
| `user_id` | `uuid` | NO | — |
| `pass_id` | `uuid` | NO | — |
| `source_event_id` | `bigint` | YES | — |
| `source_team_id` | `bigint` | YES | — |
| `allocation_source` | `character varying` | NO | `'verified_sheet'::character varying` |
| `verification_status` | `USER-DEFINED` | NO | `'verified'::verification_status` |
| `pass_delivery` | `character varying` | NO | `'online'::character varying` |
| `status` | `character varying` | NO | `'pending'::character varying` |
| `metadata` | `jsonb` | YES | — |
| `purchased_at` | `timestamp with time zone` | NO | `now()` |
| `created_at` | `timestamp with time zone` | NO | `now()` |
| `updated_at` | `timestamp with time zone` | NO | `now()` |
| `sold_by_user_id` | `uuid` | YES | — |
| `sold_price` | `numeric` | YES | — |
| `pass_given` | `boolean` | NO | `false` |
| `pass_given_at` | `timestamp with time zone` | YES | — |
| `pass_given_by` | `uuid` | YES | — |
| `pass_given_by_name` | `character varying` | YES | — |
| `day1_given` | `boolean` | NO | `false` |
| `day1_given_at` | `timestamp with time zone` | YES | — |
| `day1_given_by` | `uuid` | YES | — |
| `day1_given_by_name` | `character varying` | YES | — |
| `day2_given` | `boolean` | NO | `false` |
| `day2_given_at` | `timestamp with time zone` | YES | — |
| `day2_given_by` | `uuid` | YES | — |
| `day2_given_by_name` | `character varying` | YES | — |
| `day3_given` | `boolean` | NO | `false` |
| `day3_given_at` | `timestamp with time zone` | YES | — |
| `day3_given_by` | `uuid` | YES | — |
| `day3_given_by_name` | `character varying` | YES | — |

**Indexes:**
- `idx_confirmed_passes`: `CREATE INDEX idx_confirmed_passes ON public.pass_purchases USING btree (user_id) WHERE ((status)::text = 'confirmed'::text)`
- `idx_pass_purchase_allocation_source`: `CREATE INDEX idx_pass_purchase_allocation_source ON public.pass_purchases USING btree (allocation_source, verification_status)`
- `idx_pass_purchase_status`: `CREATE INDEX idx_pass_purchase_status ON public.pass_purchases USING btree (status)`
- `idx_pass_purchases_pass_given`: `CREATE INDEX idx_pass_purchases_pass_given ON public.pass_purchases USING btree (pass_given)`
- `idx_pp_day1_given`: `CREATE INDEX idx_pp_day1_given ON public.pass_purchases USING btree (day1_given)`
- `idx_pp_day2_given`: `CREATE INDEX idx_pp_day2_given ON public.pass_purchases USING btree (day2_given)`
- `idx_pp_day3_given`: `CREATE INDEX idx_pp_day3_given ON public.pass_purchases USING btree (day3_given)`
- `pass_purchases_pkey`: `CREATE UNIQUE INDEX pass_purchases_pkey ON public.pass_purchases USING btree (id)`
- `uq_active_pass_purchase`: `CREATE UNIQUE INDEX uq_active_pass_purchase ON public.pass_purchases USING btree (user_id, pass_id) WHERE ((status)::text = ANY (ARRAY[('pending'::character varying)::text, ('confirmed'::character varying)::text]))`

## `public.passes` (BASE TABLE)

- **Primary Key:** `id`

| Column | Type | Nullable | Default |
|---|---|---|---|
| `id` | `uuid` | NO | `gen_random_uuid()` |
| `name` | `character varying` | NO | — |
| `tier` | `character varying` | NO | — |
| `price` | `numeric` | NO | `0.00` |
| `description` | `text` | YES | — |
| `perks` | `jsonb` | YES | — |
| `is_deleted` | `boolean` | NO | `false` |
| `deleted_at` | `timestamp with time zone` | YES | — |
| `created_at` | `timestamp with time zone` | NO | `now()` |
| `updated_at` | `timestamp with time zone` | NO | `now()` |

**Indexes:**
- `passes_pkey`: `CREATE UNIQUE INDEX passes_pkey ON public.passes USING btree (id)`
- `passes_tier_key`: `CREATE UNIQUE INDEX passes_tier_key ON public.passes USING btree (tier)`

## `public.sponsor_category` (BASE TABLE)

- **Primary Key:** `sponsor_category_id`

| Column | Type | Nullable | Default |
|---|---|---|---|
| `sponsor_category_id` | `bigint` | NO | — |
| `tier` | `text` | NO | — |
| `rank` | `bigint` | YES | — |

**Indexes:**
- `sponsor_category_pkey`: `CREATE UNIQUE INDEX sponsor_category_pkey ON public.sponsor_category USING btree (sponsor_category_id)`

## `public.sponsors` (BASE TABLE)

- **Primary Key:** `sponsor_id`
- **Foreign Keys:**
  - `category_id` -> `public.sponsor_category.sponsor_category_id` (`sponsors_category_id_fkey`)
  - `created_by` -> `public.users.user_id` (`sponsors_created_by_fkey`)
  - `updated_by` -> `public.users.user_id` (`sponsors_updated_by_fkey`)

| Column | Type | Nullable | Default |
|---|---|---|---|
| `sponsor_id` | `bigint` | NO | — |
| `name` | `character varying` | NO | — |
| `website_url` | `text` | YES | — |
| `logo_url` | `text` | YES | — |
| `category_id` | `bigint` | YES | — |
| `committed_amount` | `numeric` | NO | `0.00` |
| `amount_collected` | `numeric` | NO | `0.00` |
| `amount_pending` | `numeric` | NO | `0.00` |
| `mou_signed` | `boolean` | NO | `false` |
| `contact_person` | `character varying` | YES | — |
| `contact_number` | `character varying` | YES | — |
| `email` | `text` | YES | — |
| `remarks` | `text` | YES | — |
| `created_by` | `uuid` | YES | — |
| `updated_by` | `uuid` | YES | — |
| `is_deleted` | `boolean` | NO | `false` |
| `deleted_at` | `timestamp with time zone` | YES | — |
| `created_at` | `timestamp with time zone` | NO | `now()` |
| `updated_at` | `timestamp with time zone` | NO | `now()` |
| `sponsor_type` | `text` | YES | — |

**Indexes:**
- `sponsors_pkey`: `CREATE UNIQUE INDEX sponsors_pkey ON public.sponsors USING btree (sponsor_id)`

## `public.staff_assignments` (BASE TABLE)

- **Primary Key:** `id`
- **Foreign Keys:**
  - `assigned_by` -> `public.users.user_id` (`staff_assignments_assigned_by_users_user_id_fk`)
  - `event_id` -> `public.event.event_id` (`staff_assignments_event_id_event_event_id_fk`)
  - `user_id` -> `public.users.user_id` (`staff_assignments_user_id_users_user_id_fk`)

| Column | Type | Nullable | Default |
|---|---|---|---|
| `id` | `uuid` | NO | `gen_random_uuid()` |
| `user_id` | `uuid` | NO | — |
| `event_id` | `bigint` | YES | — |
| `assigned_by` | `uuid` | YES | — |
| `created_at` | `timestamp with time zone` | NO | `now()` |
| `department` | `character varying` | YES | — |

**Indexes:**
- `staff_assignments_pkey`: `CREATE UNIQUE INDEX staff_assignments_pkey ON public.staff_assignments USING btree (id)`

## `public.stall_standee_management` (BASE TABLE)

- **Primary Key:** `id`
- **Foreign Keys:**
  - `created_by` -> `public.users.user_id` (`stall_standee_management_created_by_fkey`)
  - `updated_by` -> `public.users.user_id` (`stall_standee_management_updated_by_fkey`)

| Column | Type | Nullable | Default |
|---|---|---|---|
| `id` | `bigint` | NO | — |
| `type` | `character varying` | NO | — |
| `franchise_name` | `character varying` | NO | — |
| `person_name` | `character varying` | YES | — |
| `contact_number` | `character varying` | YES | — |
| `total_amount` | `numeric` | NO | `0.00` |
| `amount_collected` | `numeric` | NO | `0.00` |
| `amount_pending` | `numeric` | NO | `0.00` |
| `mou_signed` | `boolean` | NO | `false` |
| `location_allocated` | `character varying` | YES | — |
| `remarks` | `text` | YES | — |
| `created_by` | `uuid` | YES | — |
| `updated_by` | `uuid` | YES | — |
| `is_deleted` | `boolean` | NO | `false` |
| `created_at` | `timestamp with time zone` | NO | `now()` |
| `updated_at` | `timestamp with time zone` | NO | `now()` |

**Indexes:**
- `stall_standee_management_pkey`: `CREATE UNIQUE INDEX stall_standee_management_pkey ON public.stall_standee_management USING btree (id)`

## `public.team` (BASE TABLE)

- **Primary Key:** `team_id`
- **Foreign Keys:**
  - `event_id` -> `public.event.event_id` (`team_event_id_fkey`)
  - `leader_id` -> `public.users.user_id` (`team_leader_id_fkey`)
  - `verified_by` -> `public.users.user_id` (`team_verified_by_fkey`)

| Column | Type | Nullable | Default |
|---|---|---|---|
| `team_id` | `bigint` | NO | — |
| `event_id` | `bigint` | NO | — |
| `team_name` | `character varying` | NO | — |
| `leader_id` | `uuid` | NO | — |
| `team_code` | `character varying` | NO | — |
| `status` | `character varying` | NO | `'forming'::character varying` |
| `verification_status` | `USER-DEFINED` | NO | `'pending'::verification_status` |
| `verified_by` | `uuid` | YES | — |
| `verified_at` | `timestamp with time zone` | YES | — |
| `verification_notes` | `text` | YES | — |
| `created_at` | `timestamp with time zone` | NO | `now()` |
| `updated_at` | `timestamp with time zone` | NO | `now()` |

**Indexes:**
- `idx_team_event`: `CREATE INDEX idx_team_event ON public.team USING btree (event_id)`
- `idx_team_verification_status`: `CREATE INDEX idx_team_verification_status ON public.team USING btree (verification_status, created_at)`
- `team_event_id_team_name_key`: `CREATE UNIQUE INDEX team_event_id_team_name_key ON public.team USING btree (event_id, team_name)`
- `team_pkey`: `CREATE UNIQUE INDEX team_pkey ON public.team USING btree (team_id)`
- `team_team_code_key`: `CREATE UNIQUE INDEX team_team_code_key ON public.team USING btree (team_code)`

## `public.team_members` (BASE TABLE)

- **Primary Key:** `team_id`, `user_id`
- **Foreign Keys:**
  - `team_id` -> `public.team.team_id` (`team_members_team_id_fkey`)
  - `user_id` -> `public.users.user_id` (`team_members_user_id_fkey`)

| Column | Type | Nullable | Default |
|---|---|---|---|
| `team_id` | `bigint` | NO | — |
| `user_id` | `uuid` | NO | — |
| `joined_at` | `timestamp with time zone` | NO | `now()` |

**Indexes:**
- `idx_team_members_team_joined`: `CREATE INDEX idx_team_members_team_joined ON public.team_members USING btree (team_id, joined_at)`
- `idx_team_members_user`: `CREATE INDEX idx_team_members_user ON public.team_members USING btree (user_id)`
- `team_members_pkey`: `CREATE UNIQUE INDEX team_members_pkey ON public.team_members USING btree (team_id, user_id)`

## `public.team_payments` (BASE TABLE)

- **Primary Key:** `id`
- **Foreign Keys:**
  - `team_id` -> `public.team.team_id` (`team_payments_team_id_fkey`)
  - `verified_by` -> `public.users.user_id` (`team_payments_verified_by_fkey`)

| Column | Type | Nullable | Default |
|---|---|---|---|
| `id` | `uuid` | NO | `gen_random_uuid()` |
| `team_id` | `bigint` | NO | — |
| `amount` | `numeric` | NO | — |
| `payment_status` | `USER-DEFINED` | NO | `'pending'::payment_status` |
| `transaction_reference` | `character varying` | YES | — |
| `verified_by` | `uuid` | YES | — |
| `verified_at` | `timestamp with time zone` | YES | — |
| `created_at` | `timestamp with time zone` | NO | `now()` |
| `updated_at` | `timestamp with time zone` | NO | `now()` |

**Indexes:**
- `team_payments_pkey`: `CREATE UNIQUE INDEX team_payments_pkey ON public.team_payments USING btree (id)`

## `public.user_event_registrations` (BASE TABLE)

- **Primary Key:** `id`

| Column | Type | Nullable | Default |
|---|---|---|---|
| `id` | `integer` | NO | `nextval('user_event_registrations_id_seq'::regclass)` |
| `user_email` | `character varying` | NO | — |
| `event_id` | `character varying` | NO | — |
| `registered_at` | `timestamp with time zone` | YES | `now()` |

**Indexes:**
- `unique_user_event`: `CREATE UNIQUE INDEX unique_user_event ON public.user_event_registrations USING btree (user_email, event_id)`
- `user_event_registrations_pkey`: `CREATE UNIQUE INDEX user_event_registrations_pkey ON public.user_event_registrations USING btree (id)`

## `public.users` (BASE TABLE)

- **Primary Key:** `user_id`

| Column | Type | Nullable | Default |
|---|---|---|---|
| `user_id` | `uuid` | NO | `gen_random_uuid()` |
| `auth_user_id` | `text` | YES | — |
| `user_name` | `character varying` | NO | — |
| `email` | `text` | NO | — |
| `phone` | `character varying` | YES | — |
| `college` | `character varying` | YES | — |
| `gender` | `character varying` | YES | — |
| `role` | `USER-DEFINED` | NO | `'participant'::user_role` |
| `platform_role` | `character varying` | YES | — |
| `registration_source` | `character varying` | NO | `'online'::character varying` |
| `login_id` | `character varying` | YES | — |
| `must_change_password` | `boolean` | NO | `false` |
| `credential_email_status` | `character varying` | NO | `'pending'::character varying` |
| `credential_email_sent_at` | `timestamp with time zone` | YES | — |
| `credential_email_error` | `text` | YES | — |
| `password_setup_completed_at` | `timestamp with time zone` | YES | — |
| `password` | `text` | YES | — |
| `reset_password_token` | `text` | YES | — |
| `reset_password_expires` | `timestamp with time zone` | YES | — |
| `is_deleted` | `boolean` | NO | `false` |
| `deleted_at` | `timestamp with time zone` | YES | — |
| `registration_date` | `timestamp with time zone` | NO | `now()` |
| `updated_at` | `timestamp with time zone` | NO | `now()` |
| `pass_given` | `boolean` | NO | `false` |
| `day1_given` | `boolean` | NO | `false` |
| `day2_given` | `boolean` | NO | `false` |
| `day3_given` | `boolean` | NO | `false` |

**Indexes:**
- `idx_users_credential_email_status`: `CREATE INDEX idx_users_credential_email_status ON public.users USING btree (credential_email_status, registration_date)`
- `idx_users_role`: `CREATE INDEX idx_users_role ON public.users USING btree (role)`
- `uq_users_phone`: `CREATE UNIQUE INDEX uq_users_phone ON public.users USING btree (phone) WHERE (phone IS NOT NULL)`
- `users_auth_user_id_key`: `CREATE UNIQUE INDEX users_auth_user_id_key ON public.users USING btree (auth_user_id)`
- `users_email_key`: `CREATE UNIQUE INDEX users_email_key ON public.users USING btree (email)`
- `users_login_id_key`: `CREATE UNIQUE INDEX users_login_id_key ON public.users USING btree (login_id)`
- `users_pkey`: `CREATE UNIQUE INDEX users_pkey ON public.users USING btree (user_id)`

## `public.v_active_users` (VIEW)


| Column | Type | Nullable | Default |
|---|---|---|---|
| `user_id` | `uuid` | YES | — |
| `user_name` | `character varying` | YES | — |
| `email` | `text` | YES | — |
| `role` | `USER-DEFINED` | YES | — |
| `registration_source` | `character varying` | YES | — |
| `registration_date` | `timestamp with time zone` | YES | — |

## `public.v_event_registration_contacts` (VIEW)


| Column | Type | Nullable | Default |
|---|---|---|---|
| `registration_id` | `bigint` | YES | — |
| `event_id` | `bigint` | YES | — |
| `event_name` | `character varying` | YES | — |
| `participant_name` | `character varying` | YES | — |
| `participant_email` | `text` | YES | — |
| `participant_phone` | `character varying` | YES | — |
| `participant_college` | `character varying` | YES | — |
| `registered_by_user_id` | `uuid` | YES | — |
| `import_batch` | `character varying` | YES | — |
| `registration_status` | `character varying` | YES | — |
| `verification_status` | `USER-DEFINED` | YES | — |
| `coordinator_status` | `character varying` | YES | — |
| `registration_date` | `timestamp with time zone` | YES | — |

## `public.v_event_registration_summary` (VIEW)


| Column | Type | Nullable | Default |
|---|---|---|---|
| `event_id` | `bigint` | YES | — |
| `event_name` | `character varying` | YES | — |
| `registered_count` | `bigint` | YES | — |
| `verified_count` | `bigint` | YES | — |
| `pending_verification_count` | `bigint` | YES | — |

## `public.v_event_staff` (VIEW)


| Column | Type | Nullable | Default |
|---|---|---|---|
| `id` | `bigint` | YES | — |
| `event_id` | `bigint` | YES | — |
| `event_name` | `character varying` | YES | — |
| `user_id` | `uuid` | YES | — |
| `staff_name` | `character varying` | YES | — |
| `email` | `text` | YES | — |
| `phone` | `character varying` | YES | — |
| `staff_role` | `character varying` | YES | — |
| `can_manage_participants` | `boolean` | YES | — |
| `can_verify_registrations` | `boolean` | YES | — |
| `can_manage_teams` | `boolean` | YES | — |
| `can_view_analytics` | `boolean` | YES | — |
| `is_active` | `boolean` | YES | — |

## `public.v_import_errors` (VIEW)


| Column | Type | Nullable | Default |
|---|---|---|---|
| `import_batch` | `character varying` | YES | — |
| `staging_id` | `uuid` | YES | — |
| `raw_name` | `character varying` | YES | — |
| `raw_email` | `text` | YES | — |
| `raw_phone` | `character varying` | YES | — |
| `raw_college` | `character varying` | YES | — |
| `raw_pass_tier` | `character varying` | YES | — |
| `raw_notes` | `text` | YES | — |
| `error_msg` | `text` | YES | — |
| `created_at` | `timestamp with time zone` | YES | — |

## `public.v_pass_analytics` (VIEW)


| Column | Type | Nullable | Default |
|---|---|---|---|
| `tier` | `character varying` | YES | — |
| `confirmed_count` | `bigint` | YES | — |
| `pending_count` | `bigint` | YES | — |
| `cancelled_count` | `bigint` | YES | — |

## `public.v_pass_summary` (VIEW)


| Column | Type | Nullable | Default |
|---|---|---|---|
| `id` | `uuid` | YES | — |
| `name` | `character varying` | YES | — |
| `tier` | `character varying` | YES | — |
| `price` | `numeric` | YES | — |
| `total_confirmed` | `bigint` | YES | — |
| `physical_count` | `bigint` | YES | — |
| `online_count` | `bigint` | YES | — |
| `robo_grant_count` | `bigint` | YES | — |
| `manual_seed_count` | `bigint` | YES | — |
| `verified_sheet_count` | `bigint` | YES | — |

## `public.v_pending_credentials` (VIEW)


| Column | Type | Nullable | Default |
|---|---|---|---|
| `user_id` | `uuid` | YES | — |
| `user_name` | `character varying` | YES | — |
| `email` | `text` | YES | — |
| `login_id` | `character varying` | YES | — |
| `role` | `USER-DEFINED` | YES | — |
| `credential_email_status` | `character varying` | YES | — |
| `credential_email_sent_at` | `timestamp with time zone` | YES | — |
| `credential_email_error` | `text` | YES | — |
| `registration_date` | `timestamp with time zone` | YES | — |

## `public.v_team_robo_status` (VIEW)


| Column | Type | Nullable | Default |
|---|---|---|---|
| `event_name` | `character varying` | YES | — |
| `team_name` | `character varying` | YES | — |
| `team_status` | `character varying` | YES | — |
| `team_verification_status` | `USER-DEFINED` | YES | — |
| `leader_name` | `character varying` | YES | — |
| `leader_email` | `text` | YES | — |
| `free_gold_passes` | `integer` | YES | — |
| `member_count` | `bigint` | YES | — |
| `granted_gold_passes` | `bigint` | YES | — |
