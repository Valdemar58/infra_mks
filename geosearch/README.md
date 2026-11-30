# Поиск населенных пунктов

Локальный поиск по названиям из того же PBF, что используется для карт. Отдельного редактируемого справочника в АСУ нет. Индекс SQLite FTS5 хранится в data/places.sqlite. Население используется только для порядка результатов, отсутствие населения не исключает пункт.

Из корня infra_mks:

```sh
docker compose -f geosearch/docker-compose.yml build
./compose.sh geosearch --profile build run --rm indexer
./compose.sh geosearch up -d geosearch
```

Сборку индекса повторять после обновления valhalla/custom_files/summer/base_map.osm.pbf. Замена индекса атомарная; работающий сервис открывает свежий файл на каждом запросе. Не обновлять исходный PBF во время сборки индекса.

АСУ использует MAP_SEARCH_URL=http://geosearch:8080 из сети app-network. Сервис не публикуется наружу: запросы проходят через авторизованный API АСУ. Для локальной проверки доступны http://localhost:8082/health и /search?q=Пермь.

В закрытую сеть доставляются образ mks-geosearch и data/places.sqlite. Исходный PBF и osmium нужны только сборщику. Индекс содержит OSM ID точек, название, тип, координаты, доступные адресные подписи и население. Адресные поля могут быть пустыми; результаты всегда различимы по координатам и OSM ID. Источник данных: © OpenStreetMap contributors, ODbL; условия https://www.openstreetmap.org/copyright.
