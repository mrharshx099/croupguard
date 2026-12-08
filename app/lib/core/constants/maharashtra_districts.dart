/// Maharashtra agricultural districts with coordinates & crop-pest metadata.
class MaharashtraDistrict {
  final String name;
  final double latitude;
  final double longitude;

  const MaharashtraDistrict({
    required this.name,
    required this.latitude,
    required this.longitude,
  });
}

const List<MaharashtraDistrict> maharashtraDistricts = [
  MaharashtraDistrict(name: 'Pune', latitude: 18.5204, longitude: 73.8567),
  MaharashtraDistrict(name: 'Nashik', latitude: 19.9975, longitude: 73.7898),
  MaharashtraDistrict(name: 'Jalgaon', latitude: 21.0077, longitude: 75.5626),
  MaharashtraDistrict(name: 'Akola', latitude: 20.7002, longitude: 77.0082),
  MaharashtraDistrict(name: 'Amravati', latitude: 20.9374, longitude: 77.7796),
  MaharashtraDistrict(name: 'Nagpur', latitude: 21.1458, longitude: 79.0882),
  MaharashtraDistrict(name: 'Wardha', latitude: 20.7453, longitude: 78.6022),
  MaharashtraDistrict(name: 'Yavatmal', latitude: 20.3888, longitude: 78.1204),
  MaharashtraDistrict(name: 'Sangli', latitude: 16.8524, longitude: 74.5815),
  MaharashtraDistrict(name: 'Satara', latitude: 17.6805, longitude: 74.0183),
  MaharashtraDistrict(name: 'Kolhapur', latitude: 16.7050, longitude: 74.2433),
  MaharashtraDistrict(name: 'Solapur', latitude: 17.6599, longitude: 75.9064),
  MaharashtraDistrict(name: 'Latur', latitude: 18.4088, longitude: 76.5604),
  MaharashtraDistrict(
    name: 'Chhatrapati Sambhajinagar',
    latitude: 19.8762,
    longitude: 75.3433,
  ),
  MaharashtraDistrict(name: 'Ahilyanagar', latitude: 19.0948, longitude: 74.7480),
  MaharashtraDistrict(name: 'Nanded', latitude: 19.1383, longitude: 77.3210),
];

class PestOption {
  final String key;
  final String label;

  const PestOption({required this.key, required this.label});
}

const Map<String, List<PestOption>> cropPestsByCrop = {
  'cotton': [
    PestOption(key: 'pest_whitefly', label: 'Whitefly'),
    PestOption(key: 'pest_bollworm', label: 'Bollworm'),
    PestOption(key: 'pest_jassid', label: 'Jassid'),
    PestOption(key: 'pest_thrips', label: 'Thrips'),
  ],
  'onion': [
    PestOption(key: 'pest_thrips', label: 'Thrips'),
    PestOption(key: 'pest_caterpillar', label: 'Caterpillar'),
  ],
  'turmeric': [
    PestOption(key: 'pest_rhizome_fly', label: 'Rhizome Fly'),
    PestOption(key: 'pest_shoot_borer', label: 'Shoot Borer'),
    PestOption(key: 'pest_thrips', label: 'Thrips'),
  ],
  'groundnut': [
    PestOption(key: 'pest_aphid', label: 'Aphid'),
    PestOption(key: 'pest_thrips', label: 'Thrips'),
    PestOption(key: 'pest_leaf_miner', label: 'Leaf Miner'),
  ],
};
