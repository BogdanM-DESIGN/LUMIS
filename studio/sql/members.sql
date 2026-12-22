-- Replace the two UUIDs with the IDs from Authentication > Users. Labels can be edited.
insert into public.studio_members (id,label) values
 ('FIRST-USER-UUID','Membru 1'),
 ('SECOND-USER-UUID','Membru 2')
on conflict(id) do update set label=excluded.label;
