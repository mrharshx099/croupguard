/// Parses UTC ISO-8601 timestamps safely (even if timezone suffix is absent)
/// and formats them consistently in India Standard Time (`IST`, `UTC+05:30`).
DateTime? parseUtcTimestamp(dynamic raw) {
  if (raw == null) return null;
  if (raw is DateTime) return raw.toUtc();
  var text = raw.toString().trim();
  if (text.isEmpty) return null;

  // Normalize space separator from Python/SQL-like outputs to ISO 'T'.
  if (text.length > 10 && text[10] == ' ') {
    text = '${text.substring(0, 10)}T${text.substring(11)}';
  }

  final hasTz = RegExp(r'(Z|[+-]\d{2}:?\d{2})$', caseSensitive: false)
      .hasMatch(text);
  final parsed = DateTime.tryParse(hasTz ? text : '${text}Z');
  return parsed?.toUtc();
}

/// Formats [raw] in India Standard Time (`YYYY-MM-DD HH:mm IST`).
String formatIstTimestamp(dynamic raw) {
  if (raw == null) return '--';
  final utc = parseUtcTimestamp(raw);
  if (utc == null) return raw.toString();

  final ist = utc.add(const Duration(hours: 5, minutes: 30));
  final y = ist.year.toString().padLeft(4, '0');
  final m = ist.month.toString().padLeft(2, '0');
  final d = ist.day.toString().padLeft(2, '0');
  final hh = ist.hour.toString().padLeft(2, '0');
  final mm = ist.minute.toString().padLeft(2, '0');
  return '$y-$m-$d $hh:$mm IST';
}
