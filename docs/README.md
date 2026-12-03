# Project Documentation

This directory contains the technical documentation of the Landslide-WebGIS project.

## Documentation Index

| File | Description |
|---|---|
| `project_overview.md` | Project background, objectives, scope, and study area |
| `system_architecture.md` | Overall system architecture and component interactions |
| `data_dictionary.md` | Definitions of datasets, fields, and attributes |
| `data_sources.md` | Dataset sources, licenses, and collection methods |
| `gis_methodology.md` | Current GIS/model workflow and status of the retired rubric draft |
| `database_design.md` | Database schema, entities, relationships, and spatial data management |
| `api_specification.md` | Backend API endpoints, request and response structures |
| [qgis_postgis_setup.md](qgis_postgis_setup.md) | Hướng dẫn import ranh giới, 12 raster và bật model LR final trên BE/FE |
| [geoserver_setup.md](geoserver_setup.md) | Cài đặt liên kết từ README, publish vector/raster, bật CORS và nối WMS với FE |
| [terrain_setup.md](terrain_setup.md) | Tạo quantized-mesh từ DEM, bật terrain local và kiểm tra bằng Cesium |
| [rainfall_setup.md](rainfall_setup.md) | Kết nối Open-Meteo, lấy mưa dự báo ngày và ghi nguồn mưa trên kết quả |

## Documentation Guidelines

- Keep technical decisions documented.
- Record the source of datasets and analytical criteria.
- Update documents whenever the implementation changes.
- Ensure that GIS, database, backend, and frontend documentation use consistent terminology.


## Database and Backend

- [Database Design](database_design.md)
- [API Specification](api_specification.md)
- [Backend Development Guide](backend_development.md)
- [GIS–Backend Integration Contract](integration_contract.md)
- [Backend & Database Task Assignment](backend_db_task_assignment.md)
- [ML training and deployment boundary](ml_training_workflow.md)
