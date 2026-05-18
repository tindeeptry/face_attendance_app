import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import '../services/api_service.dart';

const String _adminPassword = 'admin123';

class AdminPasswordScreen extends StatefulWidget {
  const AdminPasswordScreen({super.key});
  @override
  State<AdminPasswordScreen> createState() => _AdminPasswordScreenState();
}

class _AdminPasswordScreenState extends State<AdminPasswordScreen> {
  final _pwCtrl   = TextEditingController();
  bool  _obscure  = true;
  bool  _error    = false;
  int   _attempts = 0;

  static const _green  = Color(0xFF00E676);
  static const _red    = Color(0xFFEF5350);
  static const _card   = Color(0xFF112240);

  void _submit() {
    if (_pwCtrl.text == _adminPassword) {
      Navigator.pushReplacement(
        context,
        MaterialPageRoute(builder: (_) => const AdminDashboardScreen()),
      );
    } else {
      setState(() {
        _error    = true;
        _attempts++;
        _pwCtrl.clear();
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('🔐 XÁC THỰC QUẢN TRỊ'),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_ios_new),
          onPressed: () => Navigator.pop(context),
        ),
      ),
      body: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [

              // Icon khoá
              Container(
                width: 90, height: 90,
                decoration: BoxDecoration(
                  color: _card,
                  shape: BoxShape.circle,
                  border: Border.all(
                    color: _error ? _red : _green.withOpacity(0.4),
                    width: 2,
                  ),
                ),
                child: Icon(
                  Icons.admin_panel_settings_rounded,
                  size: 44,
                  color: _error ? _red : _green,
                ),
              ),
              const SizedBox(height: 24),

              const Text('Khu vực quản trị',
                style: TextStyle(
                  fontSize: 20, fontWeight: FontWeight.w700,
                  color: Colors.white)),
              const SizedBox(height: 6),
              const Text('Nhập mật khẩu để tiếp tục',
                style: TextStyle(fontSize: 13, color: Color(0xFF78909C))),
              const SizedBox(height: 32),

              // Ô nhập mật khẩu
              TextField(
                controller   : _pwCtrl,
                obscureText  : _obscure,
                autofocus    : true,
                onSubmitted  : (_) => _submit(),
                decoration   : InputDecoration(
                  labelText  : 'Mật khẩu quản trị',
                  prefixIcon : const Icon(Icons.lock_outline,
                    color: Color(0xFF78909C)),
                  suffixIcon : IconButton(
                    icon: Icon(
                      _obscure
                        ? Icons.visibility_off_outlined
                        : Icons.visibility_outlined,
                      color: const Color(0xFF78909C),
                    ),
                    onPressed: () => setState(() => _obscure = !_obscure),
                  ),
                  errorText  : _error
                    ? 'Mật khẩu không đúng${_attempts > 1 ? " ($_attempts lần)" : ""}'
                    : null,
                ),
                style: const TextStyle(color: Colors.white, fontSize: 16),
              ),
              const SizedBox(height: 20),

              // Nút xác nhận
              SizedBox(
                width: double.infinity,
                child: ElevatedButton.icon(
                  onPressed: _submit,
                  icon : const Icon(Icons.login_rounded),
                  label: const Text('XÁC NHẬN'),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class AdminDashboardScreen extends StatefulWidget {
  const AdminDashboardScreen({super.key});
  @override
  State<AdminDashboardScreen> createState() => _AdminDashboardScreenState();
}

class _AdminDashboardScreenState extends State<AdminDashboardScreen>
    with SingleTickerProviderStateMixin {

  late TabController _tab;
  List<dynamic> _todayRecords  = [];
  List<dynamic> _monthSummary  = [];
  bool _loading = true;
  String _searchQuery = '';

  static const _green  = Color(0xFF00E676);
  static const _red    = Color(0xFFEF5350);
  static const _yellow = Color(0xFFFFCA28);
  static const _card   = Color(0xFF112240);
  static const _muted  = Color(0xFF78909C);

  @override
  void initState() {
    super.initState();
    _tab = TabController(length: 2, vsync: this);
    _load();
  }

  @override
  void dispose() { _tab.dispose(); super.dispose(); }

  Future<void> _load() async {
    setState(() => _loading = true);
    final results = await Future.wait([
      ApiService.getToday(),
      ApiService.getMonth(),
    ]);
    setState(() {
      _todayRecords = (results[0]['records'] as List? ?? []).reversed.toList();
      _monthSummary = results[1]['summary'] as List? ?? [];
      _loading      = false;
    });
  }

  // ── Xóa 1 bản ghi ──────────────────────────────────────────────────────
  Future<void> _deleteRecord(Map record) async {
    final confirm = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        backgroundColor: _card,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
        title: const Text('Xác nhận xoá',
          style: TextStyle(color: Colors.white, fontWeight: FontWeight.w700)),
        content: Text(
          'Xoá bản ghi chấm công của "${record['name']}" lúc ${record['time_in']}?',
          style: const TextStyle(color: Color(0xFFB0BEC5))),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Huỷ', style: TextStyle(color: Color(0xFF78909C))),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor: _red.withOpacity(0.15),
              foregroundColor: _red,
              side: BorderSide(color: _red.withOpacity(0.5)),
            ),
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Xoá'),
          ),
        ],
      ),
    );

    if (confirm != true) return;

    try {
      final url    = await ApiService.getServerUrl();
      final resp   = await http.delete(
        Uri.parse('$url/api/attendance/${record['id']}'),
        headers: {'Content-Type': 'application/json'},
      );

      if (resp.statusCode == 200) {
        _showSnack('Đã xoá bản ghi!', _green);
        _load();
      } else {
        // Nếu server chưa có API xóa → xóa khỏi danh sách local
        setState(() {
          _todayRecords.remove(record);
        });
        _showSnack('Đã xoá khỏi danh sách', _yellow);
      }
    } catch (_) {
      setState(() { _todayRecords.remove(record); });
      _showSnack('Đã xoá khỏi danh sách', _yellow);
    }
  }

  // ── Xóa tất cả hôm nay ─────────────────────────────────────────────────
  Future<void> _deleteAll() async {
    final confirm = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        backgroundColor: _card,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
        title: const Text('⚠ Xoá tất cả?',
          style: TextStyle(color: Colors.white, fontWeight: FontWeight.w700)),
        content: Text(
          'Xoá toàn bộ ${_todayRecords.length} bản ghi chấm công hôm nay?',
          style: const TextStyle(color: Color(0xFFB0BEC5))),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Huỷ', style: TextStyle(color: Color(0xFF78909C))),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor: _red.withOpacity(0.15),
              foregroundColor: _red,
              side: BorderSide(color: _red.withOpacity(0.5)),
            ),
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Xoá tất cả'),
          ),
        ],
      ),
    );

    if (confirm != true) return;
    setState(() => _todayRecords.clear());
    _showSnack('Đã xoá tất cả bản ghi hôm nay', _red);
  }

  void _showSnack(String msg, Color color) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
      content: Text(msg),
      backgroundColor: color.withOpacity(0.9),
      behavior: SnackBarBehavior.floating,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
    ));
  }

  // ── Build ────────────────────────────────────────────────────────────────
  @override
  Widget build(BuildContext context) {
    final filtered = _searchQuery.isEmpty
      ? _todayRecords
      : _todayRecords.where((r) =>
          r['name'].toString().toLowerCase()
            .contains(_searchQuery.toLowerCase())).toList();

    return Scaffold(
      appBar: AppBar(
        title: const Text('🛡 QUẢN LÝ CHẤM CÔNG'),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_ios_new),
          onPressed: () => Navigator.pop(context),
        ),
        actions: [
          IconButton(icon: const Icon(Icons.refresh), onPressed: _load),
        ],
        bottom: TabBar(
          controller: _tab,
          indicatorColor: _green,
          labelColor: _green,
          unselectedLabelColor: _muted,
          tabs: [
            Tab(text: 'Hôm nay (${_todayRecords.length})'),
            const Tab(text: 'Tháng này'),
          ],
        ),
      ),
      body: _loading
        ? const Center(child: CircularProgressIndicator(color: Color(0xFF00E676)))
        : TabBarView(
            controller: _tab,
            children: [
              _buildTodayTab(filtered),
              _buildMonthTab(),
            ],
          ),
    );
  }

  // ── Tab Hôm nay ──────────────────────────────────────────────────────────
  Widget _buildTodayTab(List filtered) {
    return Column(children: [

      // Thanh tìm kiếm + nút xóa tất cả
      Padding(
        padding: const EdgeInsets.fromLTRB(14, 12, 14, 6),
        child: Row(children: [
          Expanded(
            child: TextField(
              onChanged: (v) => setState(() => _searchQuery = v),
              decoration: InputDecoration(
                hintText   : 'Tìm theo tên...',
                prefixIcon : const Icon(Icons.search, color: Color(0xFF78909C)),
                isDense    : true,
                contentPadding: const EdgeInsets.symmetric(vertical: 10),
              ),
              style: const TextStyle(color: Colors.white),
            ),
          ),
          const SizedBox(width: 10),
          if (_todayRecords.isNotEmpty)
            IconButton(
              icon : const Icon(Icons.delete_sweep_rounded, color: Color(0xFFEF5350)),
              tooltip: 'Xoá tất cả',
              onPressed: _deleteAll,
            ),
        ]),
      ),

      // Stats bar
      Padding(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 4),
        child: Row(children: [
          _statChip('Tổng', '${_todayRecords.length}', _green),
          const SizedBox(width: 8),
          _statChip('Hiển thị', '${filtered.length}', _yellow),
          const Spacer(),
          Text(
            _searchQuery.isEmpty ? '' : 'Lọc: "$_searchQuery"',
            style: const TextStyle(fontSize: 12, color: Color(0xFF78909C))),
        ]),
      ),

      // Danh sách
      Expanded(
        child: filtered.isEmpty
          ? Center(
              child: Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  const Icon(Icons.inbox_rounded,
                    size: 48, color: Color(0xFF1E3A5F)),
                  const SizedBox(height: 12),
                  Text(
                    _searchQuery.isEmpty
                      ? 'Chưa có bản ghi hôm nay'
                      : 'Không tìm thấy "$_searchQuery"',
                    style: const TextStyle(color: Color(0xFF78909C))),
                ],
              ),
            )
          : RefreshIndicator(
              color: _green,
              onRefresh: _load,
              child: ListView.builder(
                padding: const EdgeInsets.fromLTRB(14, 4, 14, 80),
                itemCount: filtered.length,
                itemBuilder: (_, i) => _AdminRecordCard(
                  record  : filtered[i],
                  onDelete: () => _deleteRecord(filtered[i]),
                ),
              ),
            ),
      ),
    ]);
  }

  // ── Tab Tháng này ────────────────────────────────────────────────────────
  Widget _buildMonthTab() {
    if (_monthSummary.isEmpty) {
      return const Center(
        child: Text('Chưa có dữ liệu tháng này',
          style: TextStyle(color: Color(0xFF78909C))));
    }

    return ListView.builder(
      padding: const EdgeInsets.all(14),
      itemCount: _monthSummary.length,
      itemBuilder: (_, i) {
        final s = _monthSummary[i];
        return Container(
          margin: const EdgeInsets.only(bottom: 10),
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: _card,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: const Color(0xFF1E3A5F)),
          ),
          child: Row(children: [
            Container(
              width: 44, height: 44,
              decoration: BoxDecoration(
                color: _green.withOpacity(0.1),
                shape: BoxShape.circle,
              ),
              child: const Icon(Icons.person_rounded,
                color: Color(0xFF00E676), size: 22),
            ),
            const SizedBox(width: 12),
            Expanded(child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(s['name'] ?? '',
                  style: const TextStyle(
                    fontWeight: FontWeight.w700, fontSize: 15)),
                const SizedBox(height: 3),
                Text(
                  '${s['total_days'] ?? 0} ngày công  •  '
                  '${s['total_checkin'] ?? 0} lượt chấm',
                  style: const TextStyle(
                    fontSize: 12, color: Color(0xFF78909C))),
              ],
            )),
            Container(
              padding: const EdgeInsets.symmetric(
                horizontal: 12, vertical: 6),
              decoration: BoxDecoration(
                color: _green.withOpacity(0.12),
                borderRadius: BorderRadius.circular(20),
              ),
              child: Text('${s['total_days'] ?? 0} ngày',
                style: const TextStyle(
                  color: Color(0xFF00E676),
                  fontWeight: FontWeight.w700,
                  fontSize: 13)),
            ),
          ]),
        );
      },
    );
  }

  Widget _statChip(String label, String value, Color color) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
      decoration: BoxDecoration(
        color: color.withOpacity(0.1),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: color.withOpacity(0.3)),
      ),
      child: Text('$label: $value',
        style: TextStyle(
          color: color, fontSize: 12, fontWeight: FontWeight.w600)),
    );
  }
}


// ── Card bản ghi với nút xóa ──────────────────────────────────────────────
class _AdminRecordCard extends StatelessWidget {
  final Map      record;
  final VoidCallback onDelete;
  const _AdminRecordCard({required this.record, required this.onDelete});

  @override
  Widget build(BuildContext context) {
    final conf    = (record['confidence'] ?? 0.0) as num;
    final confPct = (100 - conf.clamp(0, 100)).toInt();
    final addr    = record['address']?.toString() ??
                    record['city']?.toString() ?? '';

    return Dismissible(
      key        : Key('${record['id']}_${record['time_in']}'),
      direction  : DismissDirection.endToStart,
      background : Container(
        alignment: Alignment.centerRight,
        padding: const EdgeInsets.only(right: 20),
        decoration: BoxDecoration(
          color: const Color(0xFFEF5350).withOpacity(0.15),
          borderRadius: BorderRadius.circular(12),
        ),
        child: const Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(Icons.delete_rounded, color: Color(0xFFEF5350), size: 28),
            SizedBox(height: 4),
            Text('Xoá', style: TextStyle(
              color: Color(0xFFEF5350), fontSize: 12)),
          ],
        ),
      ),
      confirmDismiss: (_) async {
        onDelete();
        return false; // Để hàm onDelete xử lý việc xóa
      },
      child: Container(
        margin: const EdgeInsets.only(bottom: 8),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: const Color(0xFF112240),
          borderRadius: BorderRadius.circular(12),
          border: Border.all(
            color: const Color(0xFF1E3A5F).withOpacity(0.6)),
        ),
        child: Row(children: [

          // Avatar
          Container(
            width: 40, height: 40,
            decoration: BoxDecoration(
              color: const Color(0xFF00E676).withOpacity(0.1),
              shape: BoxShape.circle,
            ),
            child: const Icon(Icons.person_rounded,
              color: Color(0xFF00E676), size: 20),
          ),
          const SizedBox(width: 10),

          // Thông tin
          Expanded(child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(record['name']?.toString() ?? '',
                style: const TextStyle(
                  fontWeight: FontWeight.w700, fontSize: 14)),
              const SizedBox(height: 3),
              Row(children: [
                const Icon(Icons.access_time_rounded,
                  size: 12, color: Color(0xFF64B5F6)),
                const SizedBox(width: 4),
                Text(record['time_in']?.toString() ?? '',
                  style: const TextStyle(
                    fontSize: 12, color: Color(0xFF64B5F6))),
                const SizedBox(width: 10),
                const Icon(Icons.calendar_today_rounded,
                  size: 11, color: Color(0xFF78909C)),
                const SizedBox(width: 4),
                Text(record['date']?.toString() ?? '',
                  style: const TextStyle(
                    fontSize: 11, color: Color(0xFF78909C))),
              ]),
              if (addr.isNotEmpty) ...[
                const SizedBox(height: 2),
                Row(children: [
                  const Icon(Icons.location_on_rounded,
                    size: 11, color: Color(0xFF78909C)),
                  const SizedBox(width: 4),
                  Expanded(child: Text(addr,
                    style: const TextStyle(
                      fontSize: 11, color: Color(0xFF78909C)),
                    overflow: TextOverflow.ellipsis)),
                ]),
              ],
            ],
          )),

          // Confidence + nút xóa
          Column(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 8, vertical: 3),
                decoration: BoxDecoration(
                  color: const Color(0xFF00E676).withOpacity(0.12),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Text('$confPct%',
                  style: const TextStyle(
                    color: Color(0xFF00E676),
                    fontSize: 11,
                    fontWeight: FontWeight.w700)),
              ),
              const SizedBox(height: 6),
              GestureDetector(
                onTap: onDelete,
                child: Container(
                  padding: const EdgeInsets.all(6),
                  decoration: BoxDecoration(
                    color: const Color(0xFFEF5350).withOpacity(0.1),
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: const Icon(Icons.delete_outline_rounded,
                    color: Color(0xFFEF5350), size: 18),
                ),
              ),
            ],
          ),
        ]),
      ),
    );
  }
}