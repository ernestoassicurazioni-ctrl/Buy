import React, { useState, useCallback } from 'react';
import {
  View, Text, StyleSheet, ScrollView, TouchableOpacity,
  ActivityIndicator, RefreshControl,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect } from 'expo-router';
import { BarChart3, ArrowDownCircle, ArrowUpCircle, TrendingUp, Package } from 'lucide-react-native';
import { Colors } from '../../src/colors';
import { reportsApi } from '../../src/api';

export default function ReportsScreen() {
  const [report, setReport] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [period, setPeriod] = useState('monthly');

  const loadReports = async () => {
    try {
      const data = await reportsApi.get({ period });
      setReport(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useFocusEffect(
    useCallback(() => {
      loadReports();
    }, [period])
  );

  const maxByClient = report?.by_client?.length
    ? Math.max(...report.by_client.map((c: any) => Math.max(c.loaded, c.unloaded, 1)))
    : 1;

  return (
    <SafeAreaView style={styles.container}>
      <ScrollView
        contentContainerStyle={styles.scrollContent}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); loadReports(); }} tintColor={Colors.actionPrimary} />}
      >
        <Text style={styles.title}>Statistiche</Text>

        {/* Period Selector */}
        <View style={styles.periodRow}>
          {['weekly', 'monthly', 'yearly'].map((p) => (
            <TouchableOpacity
              key={p}
              testID={`period-${p}`}
              style={[styles.periodBtn, period === p && styles.periodActive]}
              onPress={() => { setPeriod(p); setLoading(true); }}
            >
              <Text style={[styles.periodText, period === p && styles.periodTextActive]}>
                {p === 'weekly' ? 'Settimana' : p === 'monthly' ? 'Mese' : 'Anno'}
              </Text>
            </TouchableOpacity>
          ))}
        </View>

        {loading ? (
          <View style={styles.center}>
            <ActivityIndicator size="large" color={Colors.actionPrimary} />
          </View>
        ) : report ? (
          <>
            {/* Summary Cards */}
            <View style={styles.summaryRow}>
              <View style={[styles.summaryCard, { borderLeftColor: Colors.success }]}>
                <ArrowDownCircle size={20} color={Colors.success} />
                <Text style={styles.summaryNum}>{report.total_loaded}</Text>
                <Text style={styles.summaryLabel}>ENTRATI</Text>
              </View>
              <View style={[styles.summaryCard, { borderLeftColor: Colors.danger }]}>
                <ArrowUpCircle size={20} color={Colors.danger} />
                <Text style={styles.summaryNum}>{report.total_unloaded}</Text>
                <Text style={styles.summaryLabel}>USCITI</Text>
              </View>
              <View style={[styles.summaryCard, { borderLeftColor: Colors.actionPrimary }]}>
                <TrendingUp size={20} color={Colors.actionPrimary} />
                <Text style={styles.summaryNum}>{report.balance}</Text>
                <Text style={styles.summaryLabel}>SALDO</Text>
              </View>
            </View>

            {/* By Pallet Type */}
            <Text style={styles.sectionTitle}>Per Tipo Bancale</Text>
            {report.by_type && Object.entries(report.by_type).map(([type, data]: [string, any]) => (
              <View key={type} style={styles.typeRow}>
                <View style={styles.typeLabel}>
                  <Package size={16} color={Colors.actionPrimary} />
                  <Text style={styles.typeName}>{type}</Text>
                </View>
                <View style={styles.barContainer}>
                  <View style={styles.barRow}>
                    <Text style={styles.barLabel}>In</Text>
                    <View style={styles.barTrack}>
                      <View style={[styles.barFill, styles.barGreen, { width: `${Math.min((data.loaded / Math.max(data.loaded, data.unloaded, 1)) * 100, 100)}%` }]} />
                    </View>
                    <Text style={[styles.barValue, { color: Colors.success }]}>{data.loaded}</Text>
                  </View>
                  <View style={styles.barRow}>
                    <Text style={styles.barLabel}>Out</Text>
                    <View style={styles.barTrack}>
                      <View style={[styles.barFill, styles.barRed, { width: `${Math.min((data.unloaded / Math.max(data.loaded, data.unloaded, 1)) * 100, 100)}%` }]} />
                    </View>
                    <Text style={[styles.barValue, { color: Colors.danger }]}>{data.unloaded}</Text>
                  </View>
                </View>
              </View>
            ))}

            {/* By Client */}
            {report.by_client?.length > 0 && (
              <>
                <Text style={styles.sectionTitle}>Per Cliente</Text>
                {report.by_client.map((c: any, i: number) => (
                  <View key={i} style={styles.clientRow}>
                    <View style={styles.clientHeader}>
                      <Text style={styles.clientName}>{c.client_name}</Text>
                      <Text style={[styles.clientBalance, { color: c.balance >= 0 ? Colors.success : Colors.danger }]}>
                        Saldo: {c.balance >= 0 ? '+' : ''}{c.balance}
                      </Text>
                    </View>
                    <View style={styles.clientBars}>
                      <View style={styles.clientBarRow}>
                        <View style={[styles.clientBar, styles.barGreen, { width: `${(c.loaded / maxByClient) * 100}%` }]} />
                        <Text style={styles.clientBarVal}>+{c.loaded}</Text>
                      </View>
                      <View style={styles.clientBarRow}>
                        <View style={[styles.clientBar, styles.barRed, { width: `${(c.unloaded / maxByClient) * 100}%` }]} />
                        <Text style={styles.clientBarVal}>-{c.unloaded}</Text>
                      </View>
                    </View>
                  </View>
                ))}
              </>
            )}

            {report.total_loaded === 0 && report.total_unloaded === 0 && (
              <View style={styles.emptyContainer}>
                <BarChart3 size={48} color={Colors.textMuted} />
                <Text style={styles.emptyText}>Nessun dato disponibile</Text>
                <Text style={styles.emptySubtext}>Registra dei movimenti per vedere le statistiche</Text>
              </View>
            )}
          </>
        ) : null}

        <View style={{ height: 40 }} />
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.bgPrimary },
  center: { flex: 1, justifyContent: 'center', alignItems: 'center', paddingTop: 80 },
  scrollContent: { padding: 16, paddingBottom: 100 },
  title: { fontSize: 28, fontWeight: '700', color: Colors.textPrimary, marginBottom: 16 },
  periodRow: { flexDirection: 'row', gap: 8, marginBottom: 20 },
  periodBtn: { flex: 1, paddingVertical: 12, borderRadius: 8, backgroundColor: Colors.bgSecondary, alignItems: 'center', borderWidth: 1, borderColor: Colors.borderDefault },
  periodActive: { backgroundColor: Colors.actionPrimary, borderColor: Colors.actionPrimary },
  periodText: { fontSize: 14, fontWeight: '600', color: Colors.textSecondary },
  periodTextActive: { color: Colors.textInverse },
  summaryRow: { flexDirection: 'row', gap: 10, marginBottom: 24 },
  summaryCard: {
    flex: 1, backgroundColor: Colors.bgSecondary, borderRadius: 12, padding: 14,
    borderWidth: 1, borderColor: Colors.borderDefault, borderLeftWidth: 3, alignItems: 'center',
  },
  summaryNum: { fontSize: 24, fontWeight: '900', color: Colors.textPrimary, marginTop: 6 },
  summaryLabel: { fontSize: 10, fontWeight: '600', color: Colors.textMuted, marginTop: 2, letterSpacing: 1 },
  sectionTitle: { fontSize: 18, fontWeight: '700', color: Colors.textPrimary, marginBottom: 12, marginTop: 8 },
  typeRow: {
    backgroundColor: Colors.bgSecondary, borderRadius: 12, padding: 14, marginBottom: 10,
    borderWidth: 1, borderColor: Colors.borderDefault,
  },
  typeLabel: { flexDirection: 'row', alignItems: 'center', gap: 8, marginBottom: 10 },
  typeName: { fontSize: 15, fontWeight: '700', color: Colors.textPrimary },
  barContainer: { gap: 6 },
  barRow: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  barLabel: { fontSize: 11, fontWeight: '600', color: Colors.textMuted, width: 28 },
  barTrack: { flex: 1, height: 8, backgroundColor: Colors.bgTertiary, borderRadius: 4, overflow: 'hidden' },
  barFill: { height: 8, borderRadius: 4, minWidth: 2 },
  barGreen: { backgroundColor: Colors.success },
  barRed: { backgroundColor: Colors.danger },
  barValue: { fontSize: 13, fontWeight: '700', width: 36, textAlign: 'right' },
  clientRow: {
    backgroundColor: Colors.bgSecondary, borderRadius: 12, padding: 14, marginBottom: 10,
    borderWidth: 1, borderColor: Colors.borderDefault,
  },
  clientHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 },
  clientName: { fontSize: 15, fontWeight: '600', color: Colors.textPrimary },
  clientBalance: { fontSize: 14, fontWeight: '700' },
  clientBars: { gap: 4 },
  clientBarRow: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  clientBar: { height: 6, borderRadius: 3, minWidth: 2 },
  clientBarVal: { fontSize: 12, fontWeight: '600', color: Colors.textSecondary },
  emptyContainer: { alignItems: 'center', paddingTop: 60, gap: 8 },
  emptyText: { fontSize: 18, fontWeight: '600', color: Colors.textSecondary },
  emptySubtext: { fontSize: 14, color: Colors.textMuted, textAlign: 'center' },
});
