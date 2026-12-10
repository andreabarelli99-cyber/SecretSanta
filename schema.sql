create table public.groups(id text primary key,title text not null,budget text not null default '',drawn boolean not null default false);
create table public.members(id text primary key,gid text not null references public.groups(id) on delete cascade,name text not null,organizer boolean not null default false,recipient text references public.members(id),seen boolean not null default false);
alter table public.groups enable row level security;
alter table public.members enable row level security;
revoke all on public.groups,public.members from anon,authenticated;
