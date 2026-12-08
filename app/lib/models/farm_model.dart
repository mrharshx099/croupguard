class SoilNpkModel {
  final double? n;
  final double? p;
  final double? k;

  const SoilNpkModel({this.n, this.p, this.k});

  factory SoilNpkModel.fromJson(Map<String, dynamic>? json) {
    if (json == null) return const SoilNpkModel();
    return SoilNpkModel(
      n: (json['n'] as num?)?.toDouble(),
      p: (json['p'] as num?)?.toDouble(),
      k: (json['k'] as num?)?.toDouble(),
    );
  }

  Map<String, dynamic> toJson() => {
        'n': n,
        'p': p,
        'k': k,
      };
}

class FarmModel {
  final String farmId;
  final String ownerUid;
  final String name;
  final String crop;
  final String sowingDate;
  final String district;
  final double latitude;
  final double longitude;
  final SoilNpkModel soilNpk;
  final String? pairedDeviceId;
  final bool active;

  const FarmModel({
    required this.farmId,
    required this.ownerUid,
    required this.name,
    required this.crop,
    required this.sowingDate,
    required this.district,
    required this.latitude,
    required this.longitude,
    required this.soilNpk,
    this.pairedDeviceId,
    this.active = true,
  });

  factory FarmModel.fromJson(Map<String, dynamic> json) {
    return FarmModel(
      farmId: json['farmId'] as String,
      ownerUid: (json['ownerUid'] ?? '') as String,
      name: (json['name'] ?? '') as String,
      crop: (json['crop'] ?? 'cotton') as String,
      sowingDate: (json['sowingDate'] ?? '') as String,
      district: (json['district'] ?? '') as String,
      latitude: (json['latitude'] as num?)?.toDouble() ?? 18.5204,
      longitude: (json['longitude'] as num?)?.toDouble() ?? 73.8567,
      soilNpk: SoilNpkModel.fromJson(json['soilNpk'] as Map<String, dynamic>?),
      pairedDeviceId: json['pairedDeviceId'] as String?,
      active: (json['active'] as bool?) ?? true,
    );
  }

  Map<String, dynamic> toJson() => {
        'farmId': farmId,
        'ownerUid': ownerUid,
        'name': name,
        'crop': crop,
        'sowingDate': sowingDate,
        'district': district,
        'latitude': latitude,
        'longitude': longitude,
        'soilNpk': soilNpk.toJson(),
        'pairedDeviceId': pairedDeviceId,
        'active': active,
      };
}
