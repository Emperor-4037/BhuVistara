from api.app.geo_ids import validate_lus_mapping, district_geo_ids

def test_lus_13_district_mapping():
    names = ['Anantapur','Chittoor','East Godavari','Guntur','Kadapa','Krishna','Kurnool','Prakasam','Spsr Nellore','Srikakulam','Visakhapatanam','Vizianagaram','West Godavari']
    assert validate_lus_mapping(names)
    assert len({x[1] for x in district_geo_ids().values()}) == 13
