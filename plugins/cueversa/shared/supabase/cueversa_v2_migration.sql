-- Cueversa 2: identity, reservation, claim and run-log layer.
-- Apply once to the user's own Supabase project (cueversa:setup does this with
-- apply_migration). Idempotent: safe to re-run.
--
-- Two schemas:
--   cueversa_private  tables and helpers. Agents never touch these directly.
--   cueversa_api      the only functions agents call.
--
-- Supabase is authoritative for ONE thing: whether a role has already been
-- discovered, carded, claimed or applied for. Notion stays authoritative for
-- everything a human reads (notes, scores, flags, pack links).

create extension if not exists pgcrypto with schema extensions;

create schema if not exists cueversa_private;
create schema if not exists cueversa_api;

-- ---------------------------------------------------------------------------
-- Tables
-- ---------------------------------------------------------------------------

create table if not exists cueversa_private.roles (
  id uuid primary key default extensions.gen_random_uuid(),
  company text not null,
  role_title text not null,
  location text,
  status text not null default 'reserved',
  notion_page_url text,
  reserved_by_run text,
  reserved_at timestamptz,
  reservation_expires_at timestamptz,
  confirmed_at timestamptz,
  claimed_by_run text,
  claim_expires_at timestamptz,
  closed_reason text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint roles_status_check check (status in ('reserved','abandoned','backlog','ready_to_apply','applying','applied','recruiter_call','interview','offer','closed')),
  constraint chk_reservation_fields_present check (status <> 'reserved' or (reserved_at is not null and reservation_expires_at is not null)),
  constraint chk_claim_fields_present check (status <> 'applying' or (claimed_by_run is not null and claim_expires_at is not null)),
  constraint chk_closed_has_reason check (status <> 'closed' or closed_reason is not null)
);
comment on table cueversa_private.roles is 'One row per distinct job role/requisition. Authoritative for identity, dedupe and claim coordination only.';
create index if not exists ix_roles_status on cueversa_private.roles (status);
create index if not exists ix_roles_reserved_by_run on cueversa_private.roles (reserved_by_run) where reserved_by_run is not null;
create index if not exists ix_roles_claimed_by_run on cueversa_private.roles (claimed_by_run) where claimed_by_run is not null;
create index if not exists ix_roles_notion_page_url on cueversa_private.roles (notion_page_url) where notion_page_url is not null;

create table if not exists cueversa_private.role_identities (
  id uuid primary key default extensions.gen_random_uuid(),
  role_id uuid not null references cueversa_private.roles(id) on delete cascade,
  identity_type text not null check (identity_type in ('ats_requisition','canonical_url','fallback_fingerprint')),
  identity_key text not null,
  created_at timestamptz not null default now()
);
comment on table cueversa_private.role_identities is 'Aliases for a role. ats_requisition and canonical_url are strong and globally unique. fallback_fingerprint is a suspect-match signal only.';
create unique index if not exists uq_role_identity_strong on cueversa_private.role_identities (identity_type, identity_key) where identity_type in ('ats_requisition','canonical_url');
create unique index if not exists uq_role_identity_per_role on cueversa_private.role_identities (role_id, identity_type, identity_key);
create index if not exists ix_role_identities_role_id on cueversa_private.role_identities (role_id);
create index if not exists ix_role_identities_fallback_key on cueversa_private.role_identities (identity_key) where identity_type = 'fallback_fingerprint';

create table if not exists cueversa_private.status_history (
  id uuid primary key default extensions.gen_random_uuid(),
  role_id uuid not null references cueversa_private.roles(id) on delete cascade,
  from_status text,
  to_status text not null,
  reason text,
  run_id text,
  changed_at timestamptz not null default now()
);

create table if not exists cueversa_private.conflicts (
  id uuid primary key default extensions.gen_random_uuid(),
  conflict_type text not null check (conflict_type in ('identity_conflict','possible_repost','possible_duplicate','alias_ownership_conflict','same_req_two_applied','conflicting_status','same_company_distinct_roles','hygiene_closed','closed_on_merit','search_url_not_jd')),
  role_id_a uuid references cueversa_private.roles(id),
  role_id_b uuid references cueversa_private.roles(id),
  detail text,
  created_at timestamptz not null default now(),
  resolved_at timestamptz
);

create table if not exists cueversa_private.notion_cards (
  id uuid primary key default extensions.gen_random_uuid(),
  role_id uuid not null references cueversa_private.roles(id) on delete cascade,
  notion_page_id text not null,
  notion_page_url text not null,
  last_known_status text,
  is_canonical boolean not null default false,
  first_seen_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  notion_last_edited_time timestamptz,
  constraint uq_notion_card_page_id unique (notion_page_id),
  constraint uq_notion_card_page_url unique (notion_page_url)
);
create index if not exists ix_notion_cards_role_id on cueversa_private.notion_cards (role_id);
create unique index if not exists uq_notion_card_canonical_per_role on cueversa_private.notion_cards (role_id) where is_canonical;

create table if not exists cueversa_private.sync_checkpoints (
  checkpoint_name text primary key,
  cursor_value text,
  cursor_page_id text,
  updated_at timestamptz not null default now()
);

create table if not exists cueversa_private.ats_boards (
  id uuid primary key default extensions.gen_random_uuid(),
  board_name text not null unique,
  ats_type text,
  board_url text,
  last_scanned_at timestamptz,
  last_scan_status text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists cueversa_private.run_log (
  id uuid primary key default extensions.gen_random_uuid(),
  run_id text not null,
  task_name text not null,
  run_type text not null,
  started_at timestamptz not null default now(),
  finished_at timestamptz,
  status text,
  summary text,
  metrics jsonb
);
create index if not exists ix_run_log_run_id on cueversa_private.run_log (run_id);

create table if not exists cueversa_private.scan_results (
  id uuid primary key default extensions.gen_random_uuid(),
  run_id text not null,
  source_name text not null,
  items_found integer not null default 0,
  items_new integer not null default 0,
  items_duplicate integer not null default 0,
  items_error integer not null default 0,
  created_at timestamptz not null default now()
);

create table if not exists cueversa_private.application_attempts (
  id uuid primary key default extensions.gen_random_uuid(),
  role_id uuid references cueversa_private.roles(id) on delete cascade,
  run_id text not null,
  attempt_at timestamptz not null default now(),
  channel text,
  outcome text,
  blocker_reason text,
  detail text
);

create table if not exists cueversa_private.reconciliation_checkpoints (
  id uuid primary key default extensions.gen_random_uuid(),
  check_name text not null,
  last_run_at timestamptz not null default now(),
  status text,
  detail jsonb
);

-- RLS on, no policies: nothing reaches these tables through the public API.
alter table cueversa_private.roles enable row level security;
alter table cueversa_private.role_identities enable row level security;
alter table cueversa_private.status_history enable row level security;
alter table cueversa_private.conflicts enable row level security;
alter table cueversa_private.notion_cards enable row level security;
alter table cueversa_private.sync_checkpoints enable row level security;
alter table cueversa_private.ats_boards enable row level security;
alter table cueversa_private.run_log enable row level security;
alter table cueversa_private.scan_results enable row level security;
alter table cueversa_private.application_attempts enable row level security;
alter table cueversa_private.reconciliation_checkpoints enable row level security;

create or replace function cueversa_private.set_updated_at() returns trigger
language plpgsql set search_path to '' as $$
begin
  new.updated_at := now();
  return new;
end;
$$;
drop trigger if exists trg_roles_updated_at on cueversa_private.roles;
create trigger trg_roles_updated_at before update on cueversa_private.roles
  for each row execute function cueversa_private.set_updated_at();
drop trigger if exists trg_notion_cards_updated_at on cueversa_private.notion_cards;
create trigger trg_notion_cards_updated_at before update on cueversa_private.notion_cards
  for each row execute function cueversa_private.set_updated_at();

-- ---------------------------------------------------------------------------
-- Private helpers: identity validation, sanitisation, normalisation
-- ---------------------------------------------------------------------------

create or replace function cueversa_private._validate_identity_array(p_identities jsonb)
returns void language plpgsql set search_path to '' as $$
declare
  v_elem jsonb;
begin
  if p_identities is null or jsonb_typeof(p_identities) <> 'array' or jsonb_array_length(p_identities) = 0 then
    raise exception 'invalid_identities: must be a non-empty JSON array';
  end if;
  for v_elem in select * from jsonb_array_elements(p_identities) loop
    if not (v_elem ? 'type') or not (v_elem ? 'key') then
      raise exception 'invalid_identities: each element requires "type" and "key"';
    end if;
    if (v_elem->>'type') not in ('ats_requisition','canonical_url','fallback_fingerprint') then
      raise exception 'invalid_identity_type: %', (v_elem->>'type');
    end if;
    if length(trim(both from (v_elem->>'key'))) = 0 then
      raise exception 'invalid_identities: key must not be empty';
    end if;
  end loop;
end;
$$;

create or replace function cueversa_private._validate_ttl(p_ttl interval, p_min interval, p_max interval)
returns void language plpgsql set search_path to '' as $$
begin
  if p_ttl is null or p_ttl < p_min or p_ttl > p_max then
    raise exception 'invalid_ttl: must be between % and %', p_min, p_max;
  end if;
end;
$$;

create or replace function cueversa_private._normalize_ats_requisition(p_key text)
returns text language plpgsql set search_path to '' as $$
declare
  v text := trim(both from p_key);
  v_parts text[];
  v_n int;
  v_provider text;
  v_id text;
begin
  if v is null or length(v) = 0 then return null; end if;
  v_parts := string_to_array(v, ':');
  v_n := array_length(v_parts, 1);
  if v_n is null or v_n < 2 then return null; end if;
  if lower(v_parts[1]) = 'ats' and v_n >= 3 then
    v_provider := lower(v_parts[2]);
    v_id := array_to_string(v_parts[3:v_n], ':');
  elsif v_n = 3 then
    -- legacy "<provider>:<company>:<id>": the company segment carries no identity.
    v_provider := lower(v_parts[1]);
    v_id := v_parts[3];
  else
    v_provider := lower(v_parts[1]);
    v_id := array_to_string(v_parts[2:v_n], ':');
  end if;
  v_id := trim(both from v_id);
  if v_id is null or length(v_id) = 0 then return null; end if;
  return 'ats:' || v_provider || ':' || v_id;
end;
$$;

create or replace function cueversa_private._normalize_fallback_fingerprint(p_key text)
returns text language plpgsql set search_path to '' as $$
declare
  v text := lower(trim(both from p_key));
  v_rest text;
  v_parts text[];
  v_part text;
  v_out text[] := '{}';
begin
  if v is null or length(v) = 0 then return null; end if;
  v_rest := regexp_replace(v, '^(fallback:)+', '');
  if length(trim(both from v_rest)) = 0 then return null; end if;
  v_parts := string_to_array(v_rest, '|');
  foreach v_part in array v_parts loop
    v_part := trim(both from v_part);
    v_part := regexp_replace(v_part, '\s+', ' ', 'g');
    v_part := regexp_replace(v_part, '[^a-z0-9 ]+', '', 'g');
    v_part := trim(both from v_part);
    v_out := array_append(v_out, v_part);
  end loop;
  return 'fallback:' || array_to_string(v_out, '|');
end;
$$;

create or replace function cueversa_private._normalize_canonical_url(p_url text)
returns text language plpgsql set search_path to '' as $$
declare
  v_raw text := trim(both from p_url);
  v text;
  v_scheme text;
  v_host text;
  v_path text;
  v_query text;
  v_li_id text;
  v_hn_id text;
  v_param text;
  v_kv text[];
  v_kept text[] := '{}';
  v_tracking text[] := array['utm_source','utm_medium','utm_campaign','utm_term','utm_content','utm_id',
    'gclid','fbclid','msclkid','mc_cid','mc_eid','igshid','_ga','_gl','ref','ref_src','referrer','spm',
    'trk','trkcampaign','originalsubdomain','position','pagenum','refid','mkt_tok'];
begin
  if v_raw is null or length(v_raw) = 0 then return null; end if;
  if v_raw ~* '^url:' then v_raw := regexp_replace(v_raw, '^url:', '', 'i'); end if;
  v := trim(both from v_raw);
  if length(v) = 0 then return null; end if;

  if v ~ '^[a-zA-Z]+://' then
    v_scheme := lower(regexp_replace(v, '^([a-zA-Z]+)://.*$', '\1'));
    v := regexp_replace(v, '^[a-zA-Z]+://', '');
  else
    v_scheme := 'https';
  end if;

  v_host := lower(regexp_replace(v, '^([^/?#]+).*$', '\1'));
  v := regexp_replace(v, '^[^/?#]+', '');
  v_host := regexp_replace(v_host, ':(80|443)$', '');

  if position('?' in v) > 0 then
    v_path := split_part(v, '?', 1);
    v_query := split_part(substring(v from position('?' in v) + 1), '#', 1);
  else
    v_path := split_part(v, '#', 1);
    v_query := null;
  end if;
  if v_path is null or length(v_path) = 0 then v_path := '/'; end if;

  -- LinkedIn: job-view (numeric or slug-numeric, any regional host) and the
  -- guest JD API collapse to one numeric job id identity.
  if v_host like '%linkedin.com' then
    if v_path ~* '/jobs/view/' then
      v_li_id := substring(v_path from '(?i)/jobs/view/(?:[a-z0-9-]*-)?([0-9]+)(?:[/?]|$)');
    end if;
    if v_li_id is null and v_path ~* '/jobs-guest/jobs/api/jobposting/[0-9]+' then
      v_li_id := substring(v_path from '(?i)/jobs-guest/jobs/api/jobposting/([0-9]+)');
    end if;
    if v_li_id is not null and length(v_li_id) > 0 then
      return 'https://www.linkedin.com/jobs/view/' || v_li_id;
    end if;
  end if;

  -- Hacker News: the item id is the whole identity.
  if v_host = 'news.ycombinator.com' and v_path ~ '^/item' and v_query is not null then
    foreach v_param in array string_to_array(v_query, '&') loop
      v_kv := string_to_array(v_param, '=');
      if v_kv[1] is not null and lower(v_kv[1]) = 'id' and v_kv[2] is not null and length(v_kv[2]) > 0 then
        v_hn_id := v_kv[2];
      end if;
    end loop;
    if v_hn_id is not null then return 'https://news.ycombinator.com/item?id=' || v_hn_id; end if;
  end if;

  -- Generic: drop trailing slash, strip tracking params, keep (sorted) the rest,
  -- which preserves ATS identifiers such as gh_jid.
  if v_path <> '/' then
    v_path := regexp_replace(v_path, '/+$', '');
    if v_path = '' then v_path := '/'; end if;
  end if;
  if v_query is not null and length(v_query) > 0 then
    foreach v_param in array string_to_array(v_query, '&') loop
      if length(v_param) = 0 then continue; end if;
      v_kv := string_to_array(v_param, '=');
      if v_kv[1] is null or length(v_kv[1]) = 0 then continue; end if;
      if lower(v_kv[1]) = any (v_tracking) then continue; end if;
      v_kept := array_append(v_kept, v_param);
    end loop;
    if array_length(v_kept, 1) > 0 then
      select array_agg(x order by x) into v_kept from unnest(v_kept) x;
    end if;
  end if;

  v := v_scheme || '://' || v_host || v_path;
  if v_kept is not null and array_length(v_kept, 1) > 0 then
    v := v || '?' || array_to_string(v_kept, '&');
  end if;
  return v;
end;
$$;

-- A canonical_url must identify ONE requisition. Search pages, company-wide
-- listings, bare Workday tenants and generic careers pages are rejected.
create or replace function cueversa_private._sanitize_canonical_url(p_url text)
returns table(ok boolean, reason text) language plpgsql set search_path to '' as $$
declare
  v_url text := lower(trim(both from p_url));
  v_path text;
  v_query text;
begin
  if v_url is null or length(v_url) = 0 then return query select false, 'empty_url'; return; end if;
  if v_url ~ '^url:' then v_url := regexp_replace(v_url, '^url:', ''); end if;
  if v_url is null or length(v_url) = 0 then return query select false, 'empty_url'; return; end if;

  if v_url like '%linkedin.com%' then
    if v_url ~ '/jobs/view/[a-z0-9-]*[0-9]+(/|$|\?)' or v_url ~ '/jobs-guest/jobs/api/jobposting/[0-9]+' then
      return query select true, null::text; return;
    end if;
    return query select false, 'linkedin_search_or_listing_page'; return;
  end if;
  if v_url like '%lever.co%' then
    if v_url ~ 'lever\.co/[a-z0-9-]+/[a-z0-9-]{8,}' then return query select true, null::text; return; end if;
    return query select false, 'lever_company_wide_listing'; return;
  end if;
  if v_url like '%ashbyhq.com%' then
    if v_url ~ 'ashbyhq\.com/[a-z0-9-]+/[a-z0-9-]{8,}' then return query select true, null::text; return; end if;
    return query select false, 'ashby_company_wide_listing'; return;
  end if;
  if v_url like '%greenhouse.io%' then
    if v_url ~ 'greenhouse\.io/[a-z0-9-]+/jobs/[0-9]+' then return query select true, null::text; return; end if;
    return query select false, 'greenhouse_company_wide_listing'; return;
  end if;
  if v_url like '%myworkdayjobs.com%' then
    if v_url ~ '/job/[^/]+/[^/?]+[-_][a-z0-9]+' then return query select true, null::text; return; end if;
    return query select false, 'workday_bare_tenant_listing'; return;
  end if;
  if v_url ~ '[?&](q|keywords|search|category|filter)=' then
    return query select false, 'job_board_category_or_search_page'; return;
  end if;
  if v_url ~ '/(search|results|category|categories|filter|collections|browse)(/|$|\?)' then
    return query select false, 'job_board_category_or_search_page'; return;
  end if;

  v_path := regexp_replace(v_url, '^https?://[^/]+', '');
  v_query := substring(v_path from '\?(.*)$');
  v_path := regexp_replace(v_path, '\?.*$', '');
  if v_path ~ '^/?(careers|jobs)/?$' then return query select false, 'generic_careers_page'; return; end if;

  if v_path !~ '[0-9]' and (length(v_path) - length(replace(v_path, '/', ''))) < 2 then
    if v_query is not null and v_query ~ '(^|&)(id|gh_jid|job_id|jobid|req_id|requisition_id|jvid|jk)=[^&]+' then
      return query select true, null::text; return;
    end if;
    return query select false, 'no_role_specific_identifier'; return;
  end if;
  return query select true, null::text;
end;
$$;

create or replace function cueversa_private._sanitize_identities(p_identities jsonb)
returns table(clean_identities jsonb, rejected jsonb) language plpgsql set search_path to '' as $$
declare
  v_elem jsonb;
  v_type text;
  v_key text;
  v_norm text;
  v_clean jsonb := '[]'::jsonb;
  v_rejected jsonb := '[]'::jsonb;
  v_ok boolean;
  v_reason text;
begin
  for v_elem in select * from jsonb_array_elements(p_identities) loop
    v_type := v_elem->>'type';
    v_key := v_elem->>'key';
    if v_type = 'canonical_url' then
      select s.ok, s.reason into v_ok, v_reason from cueversa_private._sanitize_canonical_url(v_key) s;
      if v_ok then
        v_norm := cueversa_private._normalize_canonical_url(v_key);
        if v_norm is null or length(v_norm) = 0 then
          v_rejected := v_rejected || jsonb_build_array(jsonb_build_object('type', v_type, 'key', v_key, 'reason', 'normalization_failed'));
        else
          v_clean := v_clean || jsonb_build_array(v_elem || jsonb_build_object('key', v_norm));
        end if;
      else
        v_rejected := v_rejected || jsonb_build_array(jsonb_build_object('type', v_type, 'key', v_key, 'reason', v_reason));
      end if;
    elsif v_type = 'ats_requisition' then
      v_norm := cueversa_private._normalize_ats_requisition(v_key);
      if v_norm is null or length(v_norm) = 0 then
        v_rejected := v_rejected || jsonb_build_array(jsonb_build_object('type', v_type, 'key', v_key, 'reason', 'empty_ats_requisition'));
      else
        v_clean := v_clean || jsonb_build_array(v_elem || jsonb_build_object('key', v_norm));
      end if;
    elsif v_type = 'fallback_fingerprint' then
      v_norm := cueversa_private._normalize_fallback_fingerprint(v_key);
      if v_norm is null or length(v_norm) = 0 then
        v_rejected := v_rejected || jsonb_build_array(jsonb_build_object('type', v_type, 'key', v_key, 'reason', 'empty_fallback_fingerprint'));
      else
        v_clean := v_clean || jsonb_build_array(v_elem || jsonb_build_object('key', v_norm));
      end if;
    else
      v_clean := v_clean || jsonb_build_array(v_elem);
    end if;
  end loop;
  return query select v_clean, v_rejected;
end;
$$;

create or replace function cueversa_private._attach_new_aliases(p_role_id uuid, p_identities jsonb)
returns table(ownership_conflict_role_id uuid) language plpgsql set search_path to '' as $$
declare
  v_elem jsonb;
  v_type text;
  v_key text;
  v_owner uuid;
begin
  for v_elem in select * from jsonb_array_elements(p_identities) loop
    v_type := v_elem->>'type';
    v_key := v_elem->>'key';
    v_owner := null;
    if v_type in ('ats_requisition','canonical_url') then
      select ri.role_id into v_owner from cueversa_private.role_identities ri
      where ri.identity_type = v_type and ri.identity_key = v_key limit 1;
      if v_owner is null then
        insert into cueversa_private.role_identities (role_id, identity_type, identity_key)
        values (p_role_id, v_type, v_key) on conflict (role_id, identity_type, identity_key) do nothing;
      elsif v_owner <> p_role_id then
        insert into cueversa_private.conflicts (conflict_type, role_id_a, role_id_b, detail)
        values ('alias_ownership_conflict', p_role_id, v_owner, format('identity %s:%s already owned by another role', v_type, v_key));
        ownership_conflict_role_id := v_owner;
        return next;
      end if;
    else
      insert into cueversa_private.role_identities (role_id, identity_type, identity_key)
      values (p_role_id, v_type, v_key) on conflict (role_id, identity_type, identity_key) do nothing;
    end if;
  end loop;
  return;
end;
$$;

create or replace function cueversa_private._log_rejected(p_role_id uuid, p_rejected jsonb)
returns void language plpgsql set search_path to '' as $$
begin
  if p_rejected is not null and jsonb_array_length(p_rejected) > 0 then
    insert into cueversa_private.conflicts (conflict_type, role_id_a, role_id_b, detail)
    select 'search_url_not_jd', p_role_id, null::uuid, format('rejected %s %s: %s', r->>'type', r->>'key', r->>'reason')
    from jsonb_array_elements(p_rejected) r;
  end if;
end;
$$;

create or replace function cueversa_private._new_reserved_role(p_company text, p_role_title text, p_location text, p_run_id text)
returns uuid language plpgsql set search_path to '' as $$
declare
  v_id uuid;
begin
  insert into cueversa_private.roles (company, role_title, location, reserved_by_run, reserved_at, reservation_expires_at)
  values (p_company, p_role_title, p_location, p_run_id, now(), now() + interval '15 minutes')
  returning id into v_id;
  return v_id;
end;
$$;

create or replace function cueversa_private._register_notion_card(p_role_id uuid, p_notion_page_id text, p_notion_page_url text, p_status text, p_allow_additional boolean, p_run_id text)
returns table(ok boolean, created boolean, is_canonical boolean, conflict_type text, existing_page_id text, existing_page_url text)
language plpgsql set search_path to '' as $$
declare
  v_existing_role uuid;
  v_page_id text;
  v_page_url text;
begin
  select nc.role_id, nc.notion_page_id, nc.notion_page_url into v_existing_role, v_page_id, v_page_url
  from cueversa_private.notion_cards nc where nc.notion_page_id = p_notion_page_id;
  if found then
    if v_existing_role = p_role_id then
      update cueversa_private.notion_cards nc set notion_page_url = p_notion_page_url, last_known_status = p_status
      where nc.notion_page_id = p_notion_page_id;
      return query select true, false, nc2.is_canonical, null::text, null::text, null::text
        from cueversa_private.notion_cards nc2 where nc2.notion_page_id = p_notion_page_id;
      return;
    end if;
    insert into cueversa_private.conflicts (conflict_type, role_id_a, role_id_b, detail)
    values ('identity_conflict', p_role_id, v_existing_role, format('notion_card_role_mismatch: page %s already mapped to another role (run %s)', p_notion_page_id, p_run_id));
    return query select false, false, false, 'notion_card_role_mismatch'::text, v_page_id, v_page_url;
    return;
  end if;

  select nc.notion_page_id, nc.notion_page_url into v_page_id, v_page_url
  from cueversa_private.notion_cards nc where nc.role_id = p_role_id and nc.is_canonical limit 1;

  if not found then
    begin
      insert into cueversa_private.notion_cards (role_id, notion_page_id, notion_page_url, last_known_status, is_canonical)
      values (p_role_id, p_notion_page_id, p_notion_page_url, p_status, true);
    exception when unique_violation then
      select nc.role_id into v_existing_role from cueversa_private.notion_cards nc where nc.notion_page_id = p_notion_page_id;
      if v_existing_role = p_role_id then
        return query select true, false, true, null::text, null::text, null::text; return;
      end if;
      insert into cueversa_private.conflicts (conflict_type, role_id_a, role_id_b, detail)
      values ('identity_conflict', p_role_id, v_existing_role, format('notion_card_role_mismatch: race on page %s (run %s)', p_notion_page_id, p_run_id));
      return query select false, false, false, 'notion_card_role_mismatch'::text, p_notion_page_id, null::text; return;
    end;
    return query select true, true, true, null::text, null::text, null::text;
    return;
  end if;

  if not p_allow_additional then
    return query select false, false, false, 'second_card_refused'::text, v_page_id, v_page_url; return;
  end if;
  insert into cueversa_private.notion_cards (role_id, notion_page_id, notion_page_url, last_known_status, is_canonical)
  values (p_role_id, p_notion_page_id, p_notion_page_url, p_status, false);
  insert into cueversa_private.conflicts (conflict_type, role_id_a, role_id_b, detail)
  values ('possible_duplicate', p_role_id, p_role_id, format('duplicate_notion_card: %s recorded beside canonical %s (run %s)', p_notion_page_id, v_page_id, p_run_id));
  return query select true, true, false, 'duplicate_notion_card'::text, v_page_id, v_page_url;
end;
$$;

-- ---------------------------------------------------------------------------
-- API: dedupe and reservation
-- ---------------------------------------------------------------------------

-- Read-only. Call before spending a JD read. found=true means do not score,
-- pack or card; report the role as already known.
create or replace function cueversa_api.resolve_existing_role(p_identities jsonb)
returns table(found boolean, role_id uuid, status text, conflict_type text, conflict_role_id uuid, rejected_identities jsonb)
language plpgsql security definer set search_path to '' as $$
declare
  v_strong uuid[];
  v_fallback uuid[];
  v_clean jsonb;
  v_rejected jsonb;
begin
  perform cueversa_private._validate_identity_array(p_identities);
  select s.clean_identities, s.rejected into v_clean, v_rejected from cueversa_private._sanitize_identities(p_identities) s;

  select array_agg(distinct ri.role_id) into v_strong from cueversa_private.role_identities ri
  where ri.identity_type in ('ats_requisition','canonical_url')
    and (ri.identity_type, ri.identity_key) in (
      select (e->>'type')::text, (e->>'key')::text from jsonb_array_elements(v_clean) e
      where e->>'type' in ('ats_requisition','canonical_url'));

  if coalesce(array_length(v_strong,1),0) > 1 then
    return query select false, null::uuid, null::text, 'identity_conflict'::text, v_strong[1], v_rejected; return;
  elsif coalesce(array_length(v_strong,1),0) = 1 then
    return query select true, r.id, r.status, null::text, null::uuid, v_rejected from cueversa_private.roles r where r.id = v_strong[1]; return;
  end if;

  select array_agg(distinct ri.role_id) into v_fallback from cueversa_private.role_identities ri
  where ri.identity_type = 'fallback_fingerprint'
    and ri.identity_key in (select e->>'key' from jsonb_array_elements(v_clean) e where e->>'type' = 'fallback_fingerprint');

  if coalesce(array_length(v_fallback,1),0) > 1 then
    return query select false, null::uuid, null::text, 'identity_conflict'::text, v_fallback[1], v_rejected;
  elsif coalesce(array_length(v_fallback,1),0) = 1 then
    return query select true, r.id, r.status, 'fallback_only_match'::text, null::uuid, v_rejected from cueversa_private.roles r where r.id = v_fallback[1];
  else
    return query select false, null::uuid, null::text, null::text, null::uuid, v_rejected;
  end if;
end;
$$;

-- Call only after every hard gate passes, immediately before carding.
-- The winning reservation creates the Notion card, never the other way round.
create or replace function cueversa_api.reserve_or_resolve(p_identities jsonb, p_company text, p_role_title text, p_location text, p_run_id text)
returns table(role_id uuid, is_new boolean, status text, conflict_type text, conflict_role_id uuid, reclaimed boolean, rejected_identities jsonb)
language plpgsql security definer set search_path to '' as $$
declare
  v_strong uuid[];
  v_fallback uuid[];
  v_target uuid;
  v_target_has_strong boolean;
  v_request_has_strong boolean;
  v_ownership uuid[];
  v_reclaimed_count int;
  v_reclaimed boolean;
  v_clean jsonb;
  v_rejected jsonb;
begin
  if p_run_id is null or length(trim(both from p_run_id)) = 0 then raise exception 'invalid_run_id: must be non-empty'; end if;
  if p_company is null or length(trim(both from p_company)) = 0 then raise exception 'invalid_company: must be non-empty'; end if;
  if p_role_title is null or length(trim(both from p_role_title)) = 0 then raise exception 'invalid_role_title: must be non-empty'; end if;
  perform cueversa_private._validate_identity_array(p_identities);
  select s.clean_identities, s.rejected into v_clean, v_rejected from cueversa_private._sanitize_identities(p_identities) s;

  v_request_has_strong := exists (select 1 from jsonb_array_elements(v_clean) e where e->>'type' in ('ats_requisition','canonical_url'));

  -- Reclaim expired, never-confirmed reservations on any matching identity.
  update cueversa_private.roles r
     set reserved_by_run = p_run_id, reserved_at = now(), reservation_expires_at = now() + interval '15 minutes'
   where r.status = 'reserved' and r.reservation_expires_at < now() and r.confirmed_at is null
     and r.id in (select ri.role_id from cueversa_private.role_identities ri
                  where (ri.identity_type, ri.identity_key) in (select (e->>'type')::text, (e->>'key')::text from jsonb_array_elements(v_clean) e));
  get diagnostics v_reclaimed_count = row_count;
  v_reclaimed := v_reclaimed_count > 0;

  select array_agg(distinct ri.role_id) into v_strong from cueversa_private.role_identities ri
  where ri.identity_type in ('ats_requisition','canonical_url')
    and (ri.identity_type, ri.identity_key) in (select (e->>'type')::text, (e->>'key')::text from jsonb_array_elements(v_clean) e
                                                where e->>'type' in ('ats_requisition','canonical_url'));

  if coalesce(array_length(v_strong,1),0) > 1 then
    return query select null::uuid, false, null::text, 'identity_conflict'::text, v_strong[1], false, v_rejected; return;
  elsif coalesce(array_length(v_strong,1),0) = 1 then
    v_target := v_strong[1];
    select array_agg(x.ownership_conflict_role_id) into v_ownership from cueversa_private._attach_new_aliases(v_target, v_clean) x;
    perform cueversa_private._log_rejected(v_target, v_rejected);
    if v_ownership is not null and array_length(v_ownership,1) > 0 then
      return query select v_target, false, r.status, 'alias_ownership_conflict'::text, v_ownership[1], v_reclaimed, v_rejected from cueversa_private.roles r where r.id = v_target;
    else
      return query select v_target, false, r.status, null::text, null::uuid, v_reclaimed, v_rejected from cueversa_private.roles r where r.id = v_target;
    end if;
    return;
  end if;

  select array_agg(distinct ri.role_id) into v_fallback from cueversa_private.role_identities ri
  where ri.identity_type = 'fallback_fingerprint'
    and ri.identity_key in (select e->>'key' from jsonb_array_elements(v_clean) e where e->>'type' = 'fallback_fingerprint');

  if coalesce(array_length(v_fallback,1),0) > 1 then
    return query select null::uuid, false, null::text, 'identity_conflict'::text, v_fallback[1], false, v_rejected; return;
  elsif coalesce(array_length(v_fallback,1),0) = 1 then
    v_target := v_fallback[1];
    select exists (select 1 from cueversa_private.role_identities ri where ri.role_id = v_target and ri.identity_type in ('ats_requisition','canonical_url'))
      into v_target_has_strong;
    if v_target_has_strong then
      -- Fallback match against a strongly identified role: never auto-merge.
      v_target := cueversa_private._new_reserved_role(p_company, p_role_title, p_location, p_run_id);
      perform cueversa_private._attach_new_aliases(v_target, v_clean);
      insert into cueversa_private.conflicts (conflict_type, role_id_a, role_id_b, detail)
      values (case when v_request_has_strong then 'possible_repost' else 'possible_duplicate' end, v_target, v_fallback[1],
              case when v_request_has_strong then 'new strong identity, matching fallback fingerprint of an existing role'
                   else 'fallback-only match against an already strongly-identified role; not auto-merged' end);
      perform cueversa_private._log_rejected(v_target, v_rejected);
      return query select v_target, true, 'reserved'::text,
        (case when v_request_has_strong then 'possible_repost' else 'possible_duplicate' end)::text, v_fallback[1], false, v_rejected;
      return;
    end if;
    perform cueversa_private._attach_new_aliases(v_target, v_clean);
    perform cueversa_private._log_rejected(v_target, v_rejected);
    return query select v_target, false, r.status, null::text, null::uuid, false, v_rejected from cueversa_private.roles r where r.id = v_target;
    return;
  end if;

  begin
    v_target := cueversa_private._new_reserved_role(p_company, p_role_title, p_location, p_run_id);
    perform cueversa_private._attach_new_aliases(v_target, v_clean);
    perform cueversa_private._log_rejected(v_target, v_rejected);
    return query select v_target, true, 'reserved'::text, null::text, null::uuid, false, v_rejected;
    return;
  exception when unique_violation then
    select array_agg(distinct ri.role_id) into v_strong from cueversa_private.role_identities ri
    where ri.identity_type in ('ats_requisition','canonical_url')
      and (ri.identity_type, ri.identity_key) in (select (e->>'type')::text, (e->>'key')::text from jsonb_array_elements(v_clean) e
                                                  where e->>'type' in ('ats_requisition','canonical_url'));
    if coalesce(array_length(v_strong,1),0) = 1 then
      return query select v_strong[1], false, r.status, 'resolved_after_race'::text, null::uuid, false, v_rejected from cueversa_private.roles r where r.id = v_strong[1];
    else
      return query select null::uuid, false, null::text, 'unresolved_after_race'::text, null::uuid, false, v_rejected;
    end if;
    return;
  end;
end;
$$;

-- After the Notion card exists. ok:true, created:false is idempotent success.
create or replace function cueversa_api.confirm_notion(p_role_id uuid, p_run_id text, p_notion_page_url text, p_notion_page_id text default null)
returns table(ok boolean, created boolean, role_id uuid, status text, conflict_role_id uuid)
language plpgsql security definer set search_path to '' as $$
declare
  v_existing uuid;
  v_status text;
begin
  if p_notion_page_id is not null then
    select nc.role_id into v_existing from cueversa_private.notion_cards nc where nc.notion_page_id = p_notion_page_id;
    if v_existing is not null and v_existing <> p_role_id then
      insert into cueversa_private.conflicts (conflict_type, role_id_a, role_id_b, detail)
      values ('identity_conflict', p_role_id, v_existing, format('confirm_notion: page %s already mapped to another role (run %s); both preserved', p_notion_page_id, p_run_id));
      select cr.status into v_status from cueversa_private.roles cr where cr.id = p_role_id;
      return query select false, false, p_role_id, v_status, v_existing; return;
    end if;
    if v_existing = p_role_id then
      select cr.status into v_status from cueversa_private.roles cr where cr.id = p_role_id;
      return query select true, false, p_role_id, v_status, null::uuid; return;
    end if;
  end if;

  update cueversa_private.roles cr set notion_page_url = p_notion_page_url, confirmed_at = now(), status = 'backlog'
   where cr.id = p_role_id and cr.reserved_by_run = p_run_id and cr.status = 'reserved';
  if not found then
    select cr.status into v_status from cueversa_private.roles cr where cr.id = p_role_id;
    return query select false, false, p_role_id, v_status, null::uuid; return;
  end if;
  insert into cueversa_private.status_history (role_id, from_status, to_status, reason, run_id)
  values (p_role_id, 'reserved', 'backlog', 'confirm_notion', p_run_id);
  if p_notion_page_id is not null then
    perform cueversa_private._register_notion_card(p_role_id, p_notion_page_id, p_notion_page_url, 'backlog', false, p_run_id);
  end if;
  return query select true, true, p_role_id, 'backlog'::text, null::uuid;
end;
$$;

create or replace function cueversa_api.release_reservation(p_role_id uuid, p_run_id text)
returns table(ok boolean, role_id uuid, status text)
language plpgsql security definer set search_path to '' as $$
begin
  update cueversa_private.roles cr
     set status = 'abandoned', reserved_by_run = null, reserved_at = null, reservation_expires_at = null
   where cr.id = p_role_id and cr.reserved_by_run = p_run_id and cr.status = 'reserved';
  if not found then
    return query select false, p_role_id, r.status from cueversa_private.roles r where r.id = p_role_id; return;
  end if;
  insert into cueversa_private.status_history (role_id, from_status, to_status, reason, run_id)
  values (p_role_id, 'reserved', 'abandoned', 'release_reservation', p_run_id);
  return query select true, p_role_id, 'abandoned'::text;
end;
$$;

create or replace function cueversa_api.register_notion_card(p_role_id uuid, p_notion_page_id text, p_notion_page_url text, p_status text, p_run_id text, p_allow_additional boolean default false)
returns table(ok boolean, created boolean, is_canonical boolean, conflict_type text, existing_page_id text, existing_page_url text)
language sql security definer set search_path to '' as $$
  select * from cueversa_private._register_notion_card(p_role_id, p_notion_page_id, p_notion_page_url, p_status, p_allow_additional, p_run_id);
$$;

create or replace function cueversa_api.resolve_role_by_notion_page(p_notion_page_id text, p_notion_page_url text default null)
returns table(found boolean, role_id uuid, status text, is_canonical boolean)
language plpgsql security definer set search_path to '' as $$
declare
  v_role uuid;
  v_canon boolean;
begin
  select nc.role_id, nc.is_canonical into v_role, v_canon from cueversa_private.notion_cards nc
  where (p_notion_page_id is not null and nc.notion_page_id = p_notion_page_id)
     or (p_notion_page_url is not null and nc.notion_page_url = p_notion_page_url)
  limit 1;
  if v_role is null then
    return query select false, null::uuid, null::text, null::boolean;
  else
    return query select true, r.id, r.status, v_canon from cueversa_private.roles r where r.id = v_role;
  end if;
end;
$$;

-- ---------------------------------------------------------------------------
-- API: status and application claims
-- ---------------------------------------------------------------------------

create or replace function cueversa_api.update_status(p_role_id uuid, p_run_id text, p_new_status text, p_reason text default null)
returns table(ok boolean, role_id uuid, status text)
language plpgsql security definer set search_path to '' as $$
declare
  v_old text;
begin
  if p_new_status not in ('reserved','abandoned','backlog','ready_to_apply','applying','applied','recruiter_call','interview','offer','closed') then
    raise exception 'invalid_status: %', p_new_status;
  end if;
  if p_new_status = 'closed' and (p_reason is null or length(trim(both from p_reason)) = 0) then
    raise exception 'invalid_reason: closed status requires a non-empty reason';
  end if;
  select cr.status into v_old from cueversa_private.roles cr where cr.id = p_role_id;
  if v_old is null then raise exception 'role_not_found: %', p_role_id; end if;
  update cueversa_private.roles cr
     set status = p_new_status,
         closed_reason = case when p_new_status = 'closed' then p_reason when v_old = 'closed' then null else closed_reason end
   where cr.id = p_role_id;
  insert into cueversa_private.status_history (role_id, from_status, to_status, reason, run_id)
  values (p_role_id, v_old, p_new_status, p_reason, p_run_id);
  update cueversa_private.notion_cards nc set last_known_status = p_new_status where nc.role_id = p_role_id and nc.is_canonical;
  return query select true, p_role_id, p_new_status;
end;
$$;

create or replace function cueversa_api.claim_application(p_role_id uuid, p_run_id text, p_ttl interval default interval '10 minutes')
returns table(result text, role_id uuid, status text, claim_expires_at timestamptz)
language plpgsql security definer set search_path to '' as $$
declare
  v_status text;
  v_expires timestamptz;
begin
  if p_run_id is null or length(trim(both from p_run_id)) = 0 then raise exception 'invalid_run_id: must be non-empty'; end if;
  perform cueversa_private._validate_ttl(p_ttl, interval '1 minute', interval '24 hours');

  update cueversa_private.roles cr set status = 'applying', claimed_by_run = p_run_id, claim_expires_at = now() + p_ttl
   where cr.id = p_role_id and cr.status = 'ready_to_apply';
  if not found then
    update cueversa_private.roles cr set claimed_by_run = p_run_id, claim_expires_at = now() + p_ttl
     where cr.id = p_role_id and cr.status = 'applying' and cr.claim_expires_at < now();
  end if;
  if found then
    select cr.claim_expires_at into v_expires from cueversa_private.roles cr where cr.id = p_role_id;
    return query select 'claimed'::text, p_role_id, 'applying'::text, v_expires; return;
  end if;

  select cr.status, cr.claim_expires_at into v_status, v_expires from cueversa_private.roles cr where cr.id = p_role_id;
  if v_status is null then
    raise exception 'role_not_found: %', p_role_id;
  elsif v_status = 'applying' and v_expires >= now() then
    return query select 'already_claimed'::text, p_role_id, v_status, v_expires;
  elsif v_status in ('applied','recruiter_call','interview','offer','closed') then
    return query select 'already_applied'::text, p_role_id, v_status, null::timestamptz;
  else
    return query select ('not_claimable:' || v_status)::text, p_role_id, v_status, null::timestamptz;
  end if;
end;
$$;

create or replace function cueversa_api.claim_application_by_notion_page(p_notion_page_id text, p_run_id text, p_ttl interval default interval '10 minutes', p_notion_page_url text default null)
returns table(result text, role_id uuid, status text, claim_expires_at timestamptz)
language plpgsql security definer set search_path to '' as $$
declare
  v_role uuid;
begin
  select nc.role_id into v_role from cueversa_private.notion_cards nc
  where (p_notion_page_id is not null and nc.notion_page_id = p_notion_page_id)
     or (p_notion_page_url is not null and nc.notion_page_url = p_notion_page_url)
  limit 1;
  if v_role is null then
    return query select 'not_found'::text, null::uuid, null::text, null::timestamptz; return;
  end if;
  return query select * from cueversa_api.claim_application(v_role, p_run_id, p_ttl);
end;
$$;

create or replace function cueversa_api.complete_application(p_role_id uuid, p_run_id text, p_outcome text)
returns table(ok boolean, role_id uuid, status text)
language plpgsql security definer set search_path to '' as $$
begin
  if p_outcome not in ('applied','release') then raise exception 'invalid_outcome: %', p_outcome; end if;
  update cueversa_private.roles cr
     set status = case when p_outcome = 'applied' then 'applied' else 'ready_to_apply' end,
         claimed_by_run = null, claim_expires_at = null
   where cr.id = p_role_id and cr.claimed_by_run = p_run_id and cr.status = 'applying';
  if found then
    insert into cueversa_private.status_history (role_id, from_status, to_status, reason, run_id)
    values (p_role_id, 'applying', case when p_outcome = 'applied' then 'applied' else 'ready_to_apply' end, 'complete_application:' || p_outcome, p_run_id);
    return query select true, p_role_id, r.status from cueversa_private.roles r where r.id = p_role_id;
  else
    return query select false, p_role_id, r.status from cueversa_private.roles r where r.id = p_role_id;
  end if;
end;
$$;

create or replace function cueversa_api.release_application(p_role_id uuid, p_run_id text)
returns table(ok boolean, role_id uuid, status text)
language sql security definer set search_path to '' as $$
  select * from cueversa_api.complete_application(p_role_id, p_run_id, 'release');
$$;

-- ---------------------------------------------------------------------------
-- API: run logging
-- ---------------------------------------------------------------------------

create or replace function cueversa_api.log_run_start(p_run_id text, p_task_name text, p_run_type text)
returns uuid language plpgsql security definer set search_path to '' as $$
declare v_id uuid;
begin
  insert into cueversa_private.run_log (run_id, task_name, run_type) values (p_run_id, p_task_name, p_run_type) returning id into v_id;
  return v_id;
end;
$$;

create or replace function cueversa_api.log_run_finish(p_run_id text, p_status text, p_summary text default null, p_metrics jsonb default null)
returns boolean language plpgsql security definer set search_path to '' as $$
begin
  update cueversa_private.run_log set finished_at = now(), status = p_status, summary = p_summary, metrics = p_metrics
  where run_id = p_run_id and finished_at is null;
  return found;
end;
$$;

create or replace function cueversa_api.log_scan_result(p_run_id text, p_source_name text, p_items_found integer, p_items_new integer, p_items_duplicate integer, p_items_error integer)
returns uuid language plpgsql security definer set search_path to '' as $$
declare v_id uuid;
begin
  insert into cueversa_private.scan_results (run_id, source_name, items_found, items_new, items_duplicate, items_error)
  values (p_run_id, p_source_name, coalesce(p_items_found,0), coalesce(p_items_new,0), coalesce(p_items_duplicate,0), coalesce(p_items_error,0))
  returning id into v_id;
  return v_id;
end;
$$;

create or replace function cueversa_api.log_application_attempt(p_role_id uuid, p_run_id text, p_channel text, p_outcome text, p_blocker_reason text default null, p_detail text default null)
returns uuid language plpgsql security definer set search_path to '' as $$
declare v_id uuid;
begin
  if p_outcome not in ('submitted','form_ready','blocked','needs_review','execution_capability_gap','account_wall','not_claimable') then
    raise exception 'invalid_outcome: %', p_outcome;
  end if;
  insert into cueversa_private.application_attempts (role_id, run_id, channel, outcome, blocker_reason, detail)
  values (p_role_id, p_run_id, p_channel, p_outcome, p_blocker_reason, p_detail) returning id into v_id;
  return v_id;
end;
$$;

create or replace function cueversa_api.record_reconciliation_checkpoint(p_check_name text, p_status text, p_detail jsonb default null)
returns uuid language plpgsql security definer set search_path to '' as $$
declare v_id uuid;
begin
  insert into cueversa_private.reconciliation_checkpoints (check_name, status, detail) values (p_check_name, p_status, p_detail) returning id into v_id;
  return v_id;
end;
$$;

create or replace function cueversa_api.upsert_ats_board(p_board_name text, p_ats_type text, p_board_url text, p_last_scan_status text)
returns uuid language plpgsql security definer set search_path to '' as $$
declare v_id uuid;
begin
  insert into cueversa_private.ats_boards (board_name, ats_type, board_url, last_scanned_at, last_scan_status)
  values (p_board_name, p_ats_type, p_board_url, now(), p_last_scan_status)
  on conflict (board_name) do update set ats_type = excluded.ats_type, board_url = excluded.board_url,
    last_scanned_at = now(), last_scan_status = excluded.last_scan_status, updated_at = now()
  returning id into v_id;
  return v_id;
end;
$$;

-- ---------------------------------------------------------------------------
-- API: Notion sync cursor (weekly review is the only caller that advances it)
-- ---------------------------------------------------------------------------

create or replace function cueversa_api.get_sync_cursor(p_checkpoint_name text)
returns table(found boolean, cursor_time text, cursor_page_id text)
language plpgsql security definer set search_path to '' as $$
begin
  return query select true, s.cursor_value, s.cursor_page_id from cueversa_private.sync_checkpoints s where s.checkpoint_name = p_checkpoint_name;
  if not found then return query select false, null::text, null::text; end if;
end;
$$;

create or replace function cueversa_api.advance_sync_cursor(p_checkpoint_name text, p_cursor_time text, p_cursor_page_id text)
returns table(ok boolean, cursor_time text, cursor_page_id text)
language plpgsql security definer set search_path to '' as $$
declare
  v_old_time text;
  v_old_page text;
begin
  select s.cursor_value, s.cursor_page_id into v_old_time, v_old_page from cueversa_private.sync_checkpoints s where s.checkpoint_name = p_checkpoint_name;
  if found and (p_cursor_time::timestamptz < v_old_time::timestamptz
                or (p_cursor_time::timestamptz = v_old_time::timestamptz and p_cursor_page_id <= coalesce(v_old_page,''))) then
    return query select false, v_old_time, v_old_page; return;  -- never move backward
  end if;
  insert into cueversa_private.sync_checkpoints (checkpoint_name, cursor_value, cursor_page_id, updated_at)
  values (p_checkpoint_name, p_cursor_time, p_cursor_page_id, now())
  on conflict (checkpoint_name) do update set cursor_value = excluded.cursor_value, cursor_page_id = excluded.cursor_page_id, updated_at = now();
  return query select true, p_cursor_time, p_cursor_page_id;
end;
$$;

-- p_rows: [{"page_id","page_url","status","last_edited_time"}]. Status is the
-- Notion label (e.g. "Ready to Apply"); it is mapped to snake_case here.
create or replace function cueversa_api.sync_notion_cards_batch(p_rows jsonb, p_run_id text)
returns table(total int, synced int, noops int, unmapped int, coordination_preserved int, errors int)
language plpgsql security definer set search_path to '' as $$
declare
  v_row jsonb;
  v_role uuid;
  v_cur text;
  v_new text;
  v_total int := 0; v_synced int := 0; v_noop int := 0; v_unmapped int := 0; v_coord int := 0; v_err int := 0;
begin
  for v_row in select * from jsonb_array_elements(p_rows) loop
    v_total := v_total + 1;
    begin
      select nc.role_id into v_role from cueversa_private.notion_cards nc
      where nc.notion_page_id = v_row->>'page_id' or nc.notion_page_url = v_row->>'page_url' limit 1;
      if v_role is null then v_unmapped := v_unmapped + 1; continue; end if;
      update cueversa_private.notion_cards nc set last_known_status = v_row->>'status',
        notion_last_edited_time = nullif(v_row->>'last_edited_time','')::timestamptz
      where nc.role_id = v_role and (nc.notion_page_id = v_row->>'page_id' or nc.notion_page_url = v_row->>'page_url');
      v_new := replace(lower(trim(both from v_row->>'status')), ' ', '_');
      if v_new = 'identified' then v_new := 'backlog'; end if;
      select r.status into v_cur from cueversa_private.roles r where r.id = v_role;
      if v_cur in ('reserved','applying') then v_coord := v_coord + 1; continue; end if;  -- never stomp a live reservation or claim
      if v_new not in ('backlog','ready_to_apply','applied','recruiter_call','interview','offer','closed') or v_new = v_cur then
        v_noop := v_noop + 1; continue;
      end if;
      update cueversa_private.roles r set status = v_new,
        closed_reason = case when v_new = 'closed' then coalesce(r.closed_reason, 'notion_sync') else r.closed_reason end
      where r.id = v_role;
      insert into cueversa_private.status_history (role_id, from_status, to_status, reason, run_id) values (v_role, v_cur, v_new, 'notion_sync', p_run_id);
      v_synced := v_synced + 1;
    exception when others then
      v_err := v_err + 1;
    end;
  end loop;
  return query select v_total, v_synced, v_noop, v_unmapped, v_coord, v_err;
end;
$$;

-- ---------------------------------------------------------------------------
-- API: reports (read-only, used by digest and weekly-review)
-- ---------------------------------------------------------------------------

create or replace function cueversa_api.report_conflicts(p_unresolved_only boolean default true, p_conflict_type text default null, p_since timestamptz default null, p_until timestamptz default null)
returns table(id uuid, conflict_type text, role_id_a uuid, role_id_b uuid, detail text, created_at timestamptz, resolved_at timestamptz)
language sql security definer set search_path to '' as $$
  select c.id, c.conflict_type, c.role_id_a, c.role_id_b, c.detail, c.created_at, c.resolved_at
  from cueversa_private.conflicts c
  where (not p_unresolved_only or c.resolved_at is null)
    and (p_conflict_type is null or c.conflict_type = p_conflict_type)
    and (p_since is null or c.created_at >= p_since)
    and (p_until is null or c.created_at < p_until)
  order by c.created_at;
$$;

create or replace function cueversa_api.report_stale_reservations_and_claims()
returns table(role_id uuid, company text, role_title text, status text, holder_run text, expired_at timestamptz)
language sql security definer set search_path to '' as $$
  select r.id, r.company, r.role_title, r.status, r.reserved_by_run, r.reservation_expires_at
  from cueversa_private.roles r where r.status = 'reserved' and r.reservation_expires_at < now() and r.confirmed_at is null
  union all
  select r.id, r.company, r.role_title, r.status, r.claimed_by_run, r.claim_expires_at
  from cueversa_private.roles r where r.status = 'applying' and r.claim_expires_at < now();
$$;

create or replace function cueversa_api.report_roles_without_cards()
returns table(role_id uuid, company text, role_title text, status text, created_at timestamptz)
language sql security definer set search_path to '' as $$
  select r.id, r.company, r.role_title, r.status, r.created_at from cueversa_private.roles r
  where r.status not in ('reserved','abandoned')
    and not exists (select 1 from cueversa_private.notion_cards nc where nc.role_id = r.id);
$$;

create or replace function cueversa_api.report_roles_with_multiple_cards()
returns table(role_id uuid, company text, role_title text, card_count bigint)
language sql security definer set search_path to '' as $$
  select r.id, r.company, r.role_title, count(*) from cueversa_private.roles r
  join cueversa_private.notion_cards nc on nc.role_id = r.id
  group by r.id, r.company, r.role_title having count(*) > 1;
$$;

create or replace function cueversa_api.report_status_drift()
returns table(role_id uuid, company text, role_title text, role_status text, notion_last_known_status text, confirmed boolean)
language sql security definer set search_path to '' as $$
  select r.id, r.company, r.role_title, r.status, nc.last_known_status, r.confirmed_at is not null
  from cueversa_private.roles r join cueversa_private.notion_cards nc on nc.role_id = r.id and nc.is_canonical
  where r.confirmed_at is null
     or (nc.last_known_status is not null
         and replace(lower(nc.last_known_status), ' ', '_') <> r.status
         and not (lower(nc.last_known_status) = 'identified' and r.status = 'backlog'));
$$;

create or replace function cueversa_api.report_reconciliation_checkpoints(p_since timestamptz default now() - interval '7 days')
returns table(check_name text, status text, detail jsonb, last_run_at timestamptz)
language sql security definer set search_path to '' as $$
  select c.check_name, c.status, c.detail, c.last_run_at from cueversa_private.reconciliation_checkpoints c
  where c.last_run_at >= p_since order by c.last_run_at desc;
$$;

create or replace function cueversa_api.report_run_log(p_since timestamptz default now() - interval '7 days', p_run_type text default null)
returns table(run_id text, task_name text, run_type text, started_at timestamptz, finished_at timestamptz, status text, summary text)
language sql security definer set search_path to '' as $$
  select l.run_id, l.task_name, l.run_type, l.started_at, l.finished_at, l.status, l.summary from cueversa_private.run_log l
  where l.started_at >= p_since and (p_run_type is null or l.run_type = p_run_type) order by l.started_at desc;
$$;

create or replace function cueversa_api.report_scan_results(p_since timestamptz default now() - interval '7 days')
returns table(source_name text, runs bigint, found bigint, new bigint, duplicate bigint, error bigint)
language sql security definer set search_path to '' as $$
  select s.source_name, count(distinct s.run_id), sum(s.items_found), sum(s.items_new), sum(s.items_duplicate), sum(s.items_error)
  from cueversa_private.scan_results s where s.created_at >= p_since group by s.source_name order by 3 desc;
$$;

create or replace function cueversa_api.report_application_attempts(p_since timestamptz default now() - interval '7 days')
returns table(outcome text, attempts bigint, latest timestamptz)
language sql security definer set search_path to '' as $$
  select a.outcome, count(*), max(a.attempt_at) from cueversa_private.application_attempts a
  where a.attempt_at >= p_since group by a.outcome order by 2 desc;
$$;

create or replace function cueversa_api.report_applied_between(p_since timestamptz, p_until timestamptz default now())
returns table(role_id uuid, company text, role_title text, changed_at timestamptz, run_id text)
language sql security definer set search_path to '' as $$
  select r.id, r.company, r.role_title, h.changed_at, h.run_id
  from cueversa_private.status_history h join cueversa_private.roles r on r.id = h.role_id
  where h.to_status = 'applied' and h.changed_at >= p_since and h.changed_at < p_until order by h.changed_at;
$$;

create or replace function cueversa_api.report_ats_boards()
returns table(board_name text, ats_type text, board_url text, last_scanned_at timestamptz, last_scan_status text)
language sql security definer set search_path to '' as $$
  select b.board_name, b.ats_type, b.board_url, b.last_scanned_at, b.last_scan_status from cueversa_private.ats_boards b order by b.last_scanned_at nulls first;
$$;

-- ---------------------------------------------------------------------------
-- Lock down: nothing is reachable through the anon or authenticated roles.
-- Agents call these through the Supabase connector's execute_sql.
-- ---------------------------------------------------------------------------

revoke all on schema cueversa_private from public, anon, authenticated;
revoke all on all tables in schema cueversa_private from public, anon, authenticated;
revoke all on all functions in schema cueversa_private from public, anon, authenticated;
revoke all on schema cueversa_api from public, anon, authenticated;
revoke all on all functions in schema cueversa_api from public, anon, authenticated;
