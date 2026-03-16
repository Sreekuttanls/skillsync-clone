-- Enable the pgvector extension to work with embedding vectors
create extension if not exists vector;

-- Create a table to store candidate profiles
create table if not exists candidates (
  id uuid primary key default gen_random_uuid(),
  github_username text,
  scholar_id text,
  name text,
  bio text,
  ai_profile_summary text,
  -- Store our 1536-dimensional OpenAI embeddings
  embedding vector(1536),
  created_at timestamp with time zone default timezone('utc'::text, now())
);

-- Note: We can add an index for faster similarity searches later as the dataset grows
-- create index on candidates using hnsw (embedding vector_l2_ops);

-- Create a function to similarity search candidates using a query embedding
create or replace function match_candidates(
  query_embedding vector(1536),
  match_threshold float,
  match_count int
)
returns table (
  id uuid,
  github_username text,
  name text,
  ai_profile_summary text,
  similarity float
)
language plpgsql
as $$
begin
  return query
  select
    candidates.id,
    candidates.github_username,
    candidates.name,
    candidates.ai_profile_summary,
    1 - (candidates.embedding <=> query_embedding) as similarity
  from candidates
  where 1 - (candidates.embedding <=> query_embedding) > match_threshold
  order by candidates.embedding <=> query_embedding
  limit match_count;
end;
$$;
