LOCATION_FIELDS = (
    "codigo_ibge",
    "city",
    "latitude",
    "longitude",
    "timezone"
)


def same_location(config, cache):

    return all(
        field in config
        and field in cache
        and config[field] == cache[field]
        for field in LOCATION_FIELDS
    )
