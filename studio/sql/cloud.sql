-- Existing Studio only. Run once as owner, alongside the Cloud Studio build.
begin;
lock table public.studio_products in access exclusive mode;
create table studio_private.products_before_cloud as table public.studio_products;
alter table studio_private.products_before_cloud enable row level security;
revoke all on studio_private.products_before_cloud from public, anon, authenticated;
do $$
begin
  if exists (select * from public.studio_products except select * from studio_private.products_before_cloud)
  then raise exception 'Product backup failed'; end if;
end $$;
delete from public.studio_products;
alter table public.studio_products
  drop constraint studio_products_type_check,
  drop constraint studio_products_image_check,
  add constraint studio_products_type_check check(type in ('lamp','single','duo','trio')),
  add constraint studio_products_image_check check(image ~ '^img/[a-zA-Z0-9_-]+[.]png$');
insert into public.studio_products (source,sku,name,type,status,price_bani,notes,image,variants)
select source,sku,name,type,status,price_bani,notes,image,variants
from jsonb_populate_recordset(null::public.studio_products, $cloud$
[
  {
    "source": "cloud-cloud",
    "sku": "CL-CLOUD",
    "name": "Cloud",
    "type": "single",
    "status": "Prototip",
    "price_bani": null,
    "notes": "Colecția Cloud · Randare ilustrativă.",
    "image": "img/Cloud.png",
    "variants": [
      {
        "sku": "CL-CLOUD/01",
        "options": {
          "Abajur 1": "cloud"
        }
      }
    ]
  },
  {
    "source": "cloud-bud",
    "sku": "CL-BUD",
    "name": "Bud",
    "type": "single",
    "status": "Prototip",
    "price_bani": null,
    "notes": "Colecția Cloud · Randare ilustrativă.",
    "image": "img/Bud.png",
    "variants": [
      {
        "sku": "CL-BUD/01",
        "options": {
          "Abajur 1": "bud"
        }
      }
    ]
  },
  {
    "source": "cloud-wave",
    "sku": "CL-WAVE",
    "name": "Wave",
    "type": "single",
    "status": "Prototip",
    "price_bani": null,
    "notes": "Colecția Cloud · Randare ilustrativă.",
    "image": "img/Wave.png",
    "variants": [
      {
        "sku": "CL-WAVE/01",
        "options": {
          "Abajur 1": "wave"
        }
      }
    ]
  },
  {
    "source": "cloud-raindrops",
    "sku": "CL-RAINDROPS",
    "name": "Raindrops",
    "type": "single",
    "status": "Prototip",
    "price_bani": null,
    "notes": "Colecția Cloud · Randare ilustrativă.",
    "image": "img/Raindrops.png",
    "variants": [
      {
        "sku": "CL-RAINDROPS/01",
        "options": {
          "Abajur 1": "raindrops"
        }
      }
    ]
  },
  {
    "source": "cloud-cloud-trio",
    "sku": "CL-CLOUD-TRIO",
    "name": "Cloud Trio",
    "type": "trio",
    "status": "Prototip",
    "price_bani": null,
    "notes": "Colecția Cloud · Randare ilustrativă.",
    "image": "img/Cloud-Trio.png",
    "variants": [
      {
        "sku": "CL-CLOUD-TRIO/01",
        "options": {
          "Abajur 1": "cloud",
          "Abajur 2": "cloud",
          "Abajur 3": "cloud"
        }
      }
    ]
  },
  {
    "source": "cloud-twin",
    "sku": "CL-TWIN",
    "name": "Twin",
    "type": "duo",
    "status": "Prototip",
    "price_bani": null,
    "notes": "Colecția Cloud · Randare ilustrativă.",
    "image": "img/Twin.png",
    "variants": [
      {
        "sku": "CL-TWIN/01",
        "options": {
          "Abajur 1": "twin",
          "Abajur 2": "twin"
        }
      }
    ]
  },
  {
    "source": "cloud-pillow",
    "sku": "CL-PILLOW",
    "name": "Pillow",
    "type": "lamp",
    "status": "Prototip",
    "price_bani": null,
    "notes": "Colecția Cloud · Randare ilustrativă.",
    "image": "img/Pillow.png",
    "variants": [
      {
        "sku": "CL-PILLOW/01",
        "options": {
          "Model": "pillow"
        }
      }
    ]
  },
  {
    "source": "cloud-drift",
    "sku": "CL-DRIFT",
    "name": "Drift",
    "type": "lamp",
    "status": "Prototip",
    "price_bani": null,
    "notes": "Colecția Cloud · Randare ilustrativă.",
    "image": "img/Drift.png",
    "variants": [
      {
        "sku": "CL-DRIFT/01",
        "options": {
          "Model": "drift"
        }
      }
    ]
  }
]
$cloud$::jsonb);
commit;
