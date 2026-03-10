import React, { useState, useEffect } from 'react';
import {
  View, Text, TextInput, TouchableOpacity, StyleSheet,
  ScrollView, KeyboardAvoidingView, Platform, ActivityIndicator, Alert,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { ArrowLeft, ArrowDownCircle, ArrowUpCircle, Package, Check, Plus, Minus, Trash2, Info, Calendar } from 'lucide-react-native';
import { Colors } from '../src/colors';
import { movementsApi, clientsApi } from '../src/api';

const PALLET_TYPES = ['EPAL', 'EUR', 'A PERDERE'];

type PalletRow = { pallet_type: string; quantity: string };

const formatTodayDDMMYYYY = (d: Date = new Date()) => {
  const dd = String(d.getDate()).padStart(2, '0');
  const mm = String(d.getMonth() + 1).padStart(2, '0');
  return `${dd}/${mm}/${d.getFullYear()}`;
};

const getYesterday = () => {
  const d = new Date();
  d.setDate(d.getDate() - 1);
  return d;
};

export default function AddMovementScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ type?: string }>();
  const [movementType, setMovementType] = useState(params.type || 'carico');
  const [palletRows, setPalletRows] = useState<PalletRow[]>([{ pallet_type: 'EPAL', quantity: '' }]);
  const [clientId, setClientId] = useState('');
  const [clientName, setClientName] = useState('');
  const [notes, setNotes] = useState('');
  const [location, setLocation] = useState('');
  const [movementDate, setMovementDate] = useState(formatTodayDDMMYYYY());
  const [dateLabel, setDateLabel] = useState<'oggi' | 'ieri' | 'custom'>('oggi');
  const [tripNumber, setTripNumber] = useState('');
  const [clients, setClients] = useState<any[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [loadingClients, setLoadingClients] = useState(true);
  const [clientBalance, setClientBalance] = useState<Record<string, number> | null>(null);
  const [loadingBalance, setLoadingBalance] = useState(false);

  useEffect(() => {
    loadClients();
  }, []);

  // Load balance when client changes and movement is scarico
  useEffect(() => {
    if (movementType === 'scarico' && clientId) {
      loadBalance(clientId);
    } else if (movementType === 'scarico' && !clientId) {
      // Load global balance
      loadBalance();
    } else {
      setClientBalance(null);
    }
  }, [clientId, movementType]);

  const loadClients = async () => {
    try {
      const data = await clientsApi.getAll();
      setClients(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoadingClients(false);
    }
  };

  const loadBalance = async (cId?: string) => {
    setLoadingBalance(true);
    try {
      const data = await movementsApi.getBalance(cId);
      setClientBalance(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoadingBalance(false);
    }
  };

  const addRow = () => {
    const usedTypes = palletRows.map((r) => r.pallet_type);
    const available = PALLET_TYPES.filter((t) => !usedTypes.includes(t));
    if (available.length === 0) {
      Alert.alert('Info', 'Hai già aggiunto tutti i tipi di bancale');
      return;
    }
    setPalletRows([...palletRows, { pallet_type: available[0], quantity: '' }]);
  };

  const removeRow = (index: number) => {
    if (palletRows.length <= 1) return;
    setPalletRows(palletRows.filter((_, i) => i !== index));
  };

  const updateRow = (index: number, field: keyof PalletRow, value: string) => {
    const updated = [...palletRows];
    updated[index] = { ...updated[index], [field]: value };
    setPalletRows(updated);
  };

  const incrementQty = (index: number) => {
    const current = parseInt(palletRows[index].quantity) || 0;
    updateRow(index, 'quantity', String(current + 1));
  };

  const decrementQty = (index: number) => {
    const current = parseInt(palletRows[index].quantity) || 0;
    if (current > 0) updateRow(index, 'quantity', String(current - 1));
  };

  const totalPallets = palletRows.reduce((sum, r) => sum + (parseInt(r.quantity) || 0), 0);

  const handleSubmit = async () => {
    const validItems = palletRows.filter((r) => parseInt(r.quantity) > 0);
    if (validItems.length === 0) {
      Alert.alert('Errore', 'Inserisci almeno una quantità valida');
      return;
    }
    if (!clientId && !clientName.trim()) {
      Alert.alert('Errore', 'Seleziona o inserisci un cliente');
      return;
    }

    setSubmitting(true);
    try {
      await movementsApi.createBatch({
        movement_type: movementType,
        items: validItems.map((r) => ({ pallet_type: r.pallet_type, quantity: parseInt(r.quantity) })),
        client_id: clientId || 'manual',
        client_name: clientName.trim(),
        trip_number: tripNumber.trim(),
        notes: notes.trim(),
        location: location.trim(),
        movement_date: movementDate,
      });
      router.back();
    } catch (err: any) {
      Alert.alert('Errore', err.message || 'Impossibile salvare il movimento');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <SafeAreaView style={styles.container}>
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : 'height'} style={{ flex: 1 }}>
        <ScrollView contentContainerStyle={styles.scrollContent} keyboardShouldPersistTaps="handled">
          {/* Header */}
          <View style={styles.header}>
            <TouchableOpacity testID="back-btn" onPress={() => router.back()} style={styles.backBtn}>
              <ArrowLeft size={22} color={Colors.textPrimary} />
            </TouchableOpacity>
            <Text style={styles.title}>Nuovo Movimento</Text>
            <View style={{ width: 44 }} />
          </View>

          {/* Trip Number - Primary Reference */}
          <Text style={styles.label}>N. VIAGGIO (RIFERIMENTO)</Text>
          <TextInput
            testID="trip-number-input"
            style={styles.tripInput}
            placeholder="Es: VG-2026-042"
            placeholderTextColor={Colors.textMuted}
            value={tripNumber}
            onChangeText={setTripNumber}
            autoCapitalize="characters"
          />

          {/* Date Selector */}
          <Text style={styles.label}>DATA MOVIMENTO</Text>
          <View style={styles.dateSection}>
            <View style={styles.dateQuickRow}>
              <TouchableOpacity
                testID="date-today-btn"
                style={[styles.dateQuickBtn, dateLabel === 'oggi' && styles.dateQuickBtnActive]}
                onPress={() => { setMovementDate(formatTodayDDMMYYYY()); setDateLabel('oggi'); }}
              >
                <Text style={[styles.dateQuickText, dateLabel === 'oggi' && styles.dateQuickTextActive]}>Oggi</Text>
              </TouchableOpacity>
              <TouchableOpacity
                testID="date-yesterday-btn"
                style={[styles.dateQuickBtn, dateLabel === 'ieri' && styles.dateQuickBtnActive]}
                onPress={() => { setMovementDate(formatTodayDDMMYYYY(getYesterday())); setDateLabel('ieri'); }}
              >
                <Text style={[styles.dateQuickText, dateLabel === 'ieri' && styles.dateQuickTextActive]}>Ieri</Text>
              </TouchableOpacity>
              <TouchableOpacity
                testID="date-custom-btn"
                style={[styles.dateQuickBtn, dateLabel === 'custom' && styles.dateQuickBtnActive]}
                onPress={() => setDateLabel('custom')}
              >
                <Calendar size={16} color={dateLabel === 'custom' ? Colors.textInverse : Colors.textSecondary} />
                <Text style={[styles.dateQuickText, dateLabel === 'custom' && styles.dateQuickTextActive]}>Altra data</Text>
              </TouchableOpacity>
            </View>
            {dateLabel === 'custom' ? (
              <TextInput
                testID="date-custom-input"
                style={styles.dateInput}
                placeholder="GG/MM/AAAA"
                placeholderTextColor={Colors.textMuted}
                value={movementDate}
                onChangeText={(v) => {
                  // Auto-format with slashes
                  const clean = v.replace(/[^0-9]/g, '');
                  let formatted = clean;
                  if (clean.length > 2) formatted = clean.slice(0, 2) + '/' + clean.slice(2);
                  if (clean.length > 4) formatted = clean.slice(0, 2) + '/' + clean.slice(2, 4) + '/' + clean.slice(4, 8);
                  setMovementDate(formatted);
                }}
                keyboardType="number-pad"
                maxLength={10}
              />
            ) : (
              <View style={styles.dateDisplay}>
                <Calendar size={18} color={Colors.actionPrimary} />
                <Text style={styles.dateDisplayText}>{movementDate}</Text>
              </View>
            )}
          </View>

          {/* Movement Type */}
          <Text style={styles.label}>TIPO MOVIMENTO</Text>
          <View style={styles.typeRow}>
            <TouchableOpacity
              testID="type-carico-btn"
              style={[styles.typeBtn, movementType === 'carico' && styles.typeBtnActiveGreen]}
              onPress={() => setMovementType('carico')}
            >
              <ArrowDownCircle size={24} color={movementType === 'carico' ? Colors.success : Colors.textMuted} />
              <Text style={[styles.typeBtnText, movementType === 'carico' && { color: Colors.success }]}>CARICO</Text>
            </TouchableOpacity>
            <TouchableOpacity
              testID="type-scarico-btn"
              style={[styles.typeBtn, movementType === 'scarico' && styles.typeBtnActiveRed]}
              onPress={() => setMovementType('scarico')}
            >
              <ArrowUpCircle size={24} color={movementType === 'scarico' ? Colors.danger : Colors.textMuted} />
              <Text style={[styles.typeBtnText, movementType === 'scarico' && { color: Colors.danger }]}>SCARICO</Text>
            </TouchableOpacity>
          </View>

          {/* Balance banner for scarico */}
          {movementType === 'scarico' && clientBalance && (
            <View testID="balance-banner" style={styles.balanceBanner}>
              <View style={styles.balanceBannerHeader}>
                <Info size={16} color={Colors.info} />
                <Text style={styles.balanceBannerTitle}>
                  Saldo disponibile{clientId ? '' : ' (totale)'}
                </Text>
              </View>
              <View style={styles.balanceChips}>
                {PALLET_TYPES.map((pt) => {
                  const bal = clientBalance[pt] || 0;
                  return (
                    <View key={pt} testID={`balance-${pt}`} style={[styles.balanceChip, bal <= 0 && styles.balanceChipZero]}>
                      <Text style={styles.balanceChipType}>{pt}</Text>
                      <Text style={[styles.balanceChipVal, bal <= 0 && { color: Colors.danger }]}>{bal}</Text>
                    </View>
                  );
                })}
              </View>
            </View>
          )}
          {movementType === 'scarico' && loadingBalance && (
            <ActivityIndicator color={Colors.info} style={{ marginBottom: 12 }} />
          )}

          {/* Pallet Rows */}
          <View style={styles.palletHeader}>
            <Text style={styles.label}>BANCALI</Text>
            {palletRows.length < PALLET_TYPES.length && (
              <TouchableOpacity testID="add-pallet-row-btn" onPress={addRow} style={styles.addRowBtn}>
                <Plus size={16} color={Colors.actionPrimary} />
                <Text style={styles.addRowText}>Aggiungi tipo</Text>
              </TouchableOpacity>
            )}
          </View>

          {palletRows.map((row, index) => {
            const usedTypes = palletRows.map((r, i) => (i !== index ? r.pallet_type : null)).filter(Boolean);
            const availableTypes = PALLET_TYPES.filter((t) => t === row.pallet_type || !usedTypes.includes(t));
            const availableForType = movementType === 'scarico' && clientBalance ? (clientBalance[row.pallet_type] || 0) : null;

            return (
              <View key={index} testID={`pallet-row-${index}`} style={styles.palletRowCard}>
                {/* Type selector */}
                <View style={styles.palletTypeRow}>
                  {availableTypes.map((pt) => (
                    <TouchableOpacity
                      key={pt}
                      testID={`pallet-type-${index}-${pt}`}
                      style={[styles.palletTypeChip, row.pallet_type === pt && styles.palletTypeChipActive]}
                      onPress={() => updateRow(index, 'pallet_type', pt)}
                    >
                      <Package size={14} color={row.pallet_type === pt ? Colors.textInverse : Colors.actionPrimary} />
                      <Text style={[styles.palletTypeText, row.pallet_type === pt && styles.palletTypeTextActive]}>{pt}</Text>
                    </TouchableOpacity>
                  ))}
                </View>

                {/* Available indicator for scarico */}
                {availableForType !== null && (
                  <View style={styles.availableRow}>
                    <Text style={styles.availableText}>
                      Disponibili: <Text style={[styles.availableNum, availableForType <= 0 && { color: Colors.danger }]}>{availableForType}</Text>
                    </Text>
                  </View>
                )}

                {/* Quantity with +/- */}
                <View style={styles.quantityRow}>
                  <Text style={styles.qtyLabel}>Quantità:</Text>
                  <View style={styles.qtyControls}>
                    <TouchableOpacity testID={`qty-minus-${index}`} onPress={() => decrementQty(index)} style={styles.qtyBtn}>
                      <Minus size={20} color={Colors.textPrimary} />
                    </TouchableOpacity>
                    <TextInput
                      testID={`qty-input-${index}`}
                      style={styles.qtyInput}
                      value={row.quantity}
                      onChangeText={(v) => updateRow(index, 'quantity', v.replace(/[^0-9]/g, ''))}
                      keyboardType="number-pad"
                      placeholder="0"
                      placeholderTextColor={Colors.textMuted}
                      textAlign="center"
                    />
                    <TouchableOpacity testID={`qty-plus-${index}`} onPress={() => incrementQty(index)} style={[styles.qtyBtn, styles.qtyBtnPlus]}>
                      <Plus size={20} color={Colors.textInverse} />
                    </TouchableOpacity>
                  </View>
                  {palletRows.length > 1 && (
                    <TouchableOpacity testID={`remove-row-${index}`} onPress={() => removeRow(index)} style={styles.removeRowBtn}>
                      <Trash2 size={18} color={Colors.danger} />
                    </TouchableOpacity>
                  )}
                </View>
              </View>
            );
          })}

          {/* Total Summary */}
          {palletRows.length > 1 && (
            <View style={styles.totalBanner}>
              <Text style={styles.totalLabel}>Totale bancali:</Text>
              <Text style={styles.totalNumber}>{totalPallets}</Text>
            </View>
          )}

          {/* Client */}
          <Text style={styles.label}>CLIENTE</Text>
          {loadingClients ? (
            <ActivityIndicator color={Colors.actionPrimary} style={{ marginBottom: 16 }} />
          ) : clients.length > 0 ? (
            <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.clientScroll} contentContainerStyle={styles.clientScrollContent}>
              {clients.map((c) => (
                <TouchableOpacity
                  key={c.id}
                  testID={`select-client-${c.id}`}
                  style={[styles.clientChip, clientId === c.id && styles.clientChipActive]}
                  onPress={() => { setClientId(c.id); setClientName(c.name); }}
                >
                  <Text style={[styles.clientChipText, clientId === c.id && styles.clientChipTextActive]}>{c.name}</Text>
                  {clientId === c.id && <Check size={14} color={Colors.textInverse} />}
                </TouchableOpacity>
              ))}
            </ScrollView>
          ) : null}

          <TextInput
            testID="client-name-input"
            style={styles.input}
            placeholder="Nome cliente (o seleziona sopra)"
            placeholderTextColor={Colors.textMuted}
            value={clientName}
            onChangeText={(t) => { setClientName(t); setClientId(''); }}
          />

          {/* Location */}
          <Text style={styles.label}>LUOGO (OPZIONALE)</Text>
          <TextInput
            testID="location-input"
            style={styles.input}
            placeholder="Es: Magazzino Milano"
            placeholderTextColor={Colors.textMuted}
            value={location}
            onChangeText={setLocation}
          />

          {/* Notes */}
          <Text style={styles.label}>NOTE (OPZIONALE)</Text>
          <TextInput
            testID="notes-input"
            style={[styles.input, styles.textArea]}
            placeholder="Aggiungi note..."
            placeholderTextColor={Colors.textMuted}
            value={notes}
            onChangeText={setNotes}
            multiline
            numberOfLines={3}
          />

          {/* Submit */}
          <TouchableOpacity
            testID="save-movement-btn"
            style={[styles.submitBtn, submitting && styles.submitBtnDisabled]}
            onPress={handleSubmit}
            disabled={submitting}
          >
            {submitting ? (
              <ActivityIndicator color={Colors.textInverse} />
            ) : (
              <Text style={styles.submitBtnText}>
                SALVA {movementType === 'carico' ? 'CARICO' : 'SCARICO'} ({totalPallets} bancali)
              </Text>
            )}
          </TouchableOpacity>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: Colors.bgPrimary },
  scrollContent: { padding: 16, paddingBottom: 100 },
  header: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: 24 },
  backBtn: { padding: 10, borderRadius: 10, backgroundColor: Colors.bgSecondary, borderWidth: 1, borderColor: Colors.borderDefault },
  title: { fontSize: 22, fontWeight: '700', color: Colors.textPrimary },
  label: { fontSize: 12, fontWeight: '600', color: Colors.textMuted, letterSpacing: 1, marginBottom: 8, marginTop: 4 },
  tripInput: {
    backgroundColor: Colors.bgSecondary, borderWidth: 2, borderColor: Colors.info,
    borderRadius: 10, height: 56, paddingHorizontal: 16, marginBottom: 16,
    color: Colors.textPrimary, fontSize: 18, fontWeight: '700', letterSpacing: 1,
  },
  typeRow: { flexDirection: 'row', gap: 12, marginBottom: 16 },
  typeBtn: {
    flex: 1, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 8,
    paddingVertical: 16, borderRadius: 12, backgroundColor: Colors.bgSecondary,
    borderWidth: 2, borderColor: Colors.borderDefault,
  },
  typeBtnActiveGreen: { borderColor: Colors.success, backgroundColor: 'rgba(34,197,94,0.1)' },
  typeBtnActiveRed: { borderColor: Colors.danger, backgroundColor: 'rgba(239,68,68,0.1)' },
  typeBtnText: { fontSize: 16, fontWeight: '700', color: Colors.textMuted },

  // Balance banner
  balanceBanner: {
    backgroundColor: 'rgba(59,130,246,0.08)', borderRadius: 12, padding: 14,
    marginBottom: 16, borderWidth: 1, borderColor: 'rgba(59,130,246,0.25)',
  },
  balanceBannerHeader: { flexDirection: 'row', alignItems: 'center', gap: 8, marginBottom: 10 },
  balanceBannerTitle: { fontSize: 13, fontWeight: '600', color: Colors.info },
  balanceChips: { flexDirection: 'row', gap: 8 },
  balanceChip: {
    flex: 1, backgroundColor: Colors.bgSecondary, borderRadius: 8, padding: 10,
    alignItems: 'center', borderWidth: 1, borderColor: Colors.borderDefault,
  },
  balanceChipZero: { borderColor: 'rgba(239,68,68,0.3)' },
  balanceChipType: { fontSize: 10, fontWeight: '700', color: Colors.textMuted, letterSpacing: 0.5, marginBottom: 4 },
  balanceChipVal: { fontSize: 20, fontWeight: '900', color: Colors.textPrimary },

  // Pallet rows
  palletHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 },
  addRowBtn: { flexDirection: 'row', alignItems: 'center', gap: 4, paddingVertical: 6, paddingHorizontal: 12, borderRadius: 8, backgroundColor: 'rgba(245,158,11,0.1)' },
  addRowText: { fontSize: 13, fontWeight: '600', color: Colors.actionPrimary },
  palletRowCard: {
    backgroundColor: Colors.bgSecondary, borderRadius: 12, padding: 14, marginBottom: 10,
    borderWidth: 1, borderColor: Colors.borderDefault,
  },
  palletTypeRow: { flexDirection: 'row', gap: 8, marginBottom: 10 },
  palletTypeChip: {
    flexDirection: 'row', alignItems: 'center', gap: 4,
    paddingHorizontal: 12, paddingVertical: 8, borderRadius: 8,
    backgroundColor: Colors.bgPrimary, borderWidth: 1, borderColor: Colors.borderDefault,
  },
  palletTypeChipActive: { backgroundColor: Colors.actionPrimary, borderColor: Colors.actionPrimary },
  palletTypeText: { fontSize: 13, fontWeight: '700', color: Colors.actionPrimary },
  palletTypeTextActive: { color: Colors.textInverse },

  // Available info
  availableRow: { marginBottom: 10, paddingLeft: 4 },
  availableText: { fontSize: 12, color: Colors.textSecondary },
  availableNum: { fontWeight: '700', color: Colors.info, fontSize: 13 },

  quantityRow: { flexDirection: 'row', alignItems: 'center', gap: 12 },
  qtyLabel: { fontSize: 14, color: Colors.textSecondary, fontWeight: '500' },
  qtyControls: { flexDirection: 'row', alignItems: 'center', flex: 1 },
  qtyBtn: {
    width: 44, height: 44, borderRadius: 10, backgroundColor: Colors.bgTertiary,
    justifyContent: 'center', alignItems: 'center',
  },
  qtyBtnPlus: { backgroundColor: Colors.actionPrimary },
  qtyInput: {
    flex: 1, height: 44, backgroundColor: Colors.bgPrimary, borderRadius: 8,
    borderWidth: 1, borderColor: Colors.borderDefault,
    color: Colors.textPrimary, fontSize: 20, fontWeight: '700',
    marginHorizontal: 8,
  },
  removeRowBtn: { padding: 10 },

  // Total
  totalBanner: {
    flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center',
    backgroundColor: 'rgba(245,158,11,0.1)', borderRadius: 10, padding: 14,
    marginBottom: 16, borderWidth: 1, borderColor: Colors.actionPrimary,
  },
  totalLabel: { fontSize: 15, fontWeight: '600', color: Colors.actionPrimary },
  totalNumber: { fontSize: 24, fontWeight: '900', color: Colors.actionPrimary },

  // Date section
  dateSection: { marginBottom: 16 },
  dateQuickRow: { flexDirection: 'row', gap: 8, marginBottom: 10 },
  dateQuickBtn: {
    flex: 1, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 6,
    paddingVertical: 12, borderRadius: 8, backgroundColor: Colors.bgSecondary,
    borderWidth: 1, borderColor: Colors.borderDefault,
  },
  dateQuickBtnActive: { backgroundColor: Colors.actionPrimary, borderColor: Colors.actionPrimary },
  dateQuickText: { fontSize: 14, fontWeight: '600', color: Colors.textSecondary },
  dateQuickTextActive: { color: Colors.textInverse },
  dateInput: {
    backgroundColor: Colors.bgSecondary, borderWidth: 1, borderColor: Colors.borderDefault,
    borderRadius: 8, height: 52, paddingHorizontal: 16,
    color: Colors.textPrimary, fontSize: 18, fontWeight: '700', textAlign: 'center',
  },
  dateDisplay: {
    flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 10,
    backgroundColor: Colors.bgSecondary, borderRadius: 8, paddingVertical: 14,
    borderWidth: 1, borderColor: Colors.borderDefault,
  },
  dateDisplayText: { fontSize: 18, fontWeight: '700', color: Colors.textPrimary },

  input: {
    backgroundColor: Colors.bgSecondary, borderWidth: 1, borderColor: Colors.borderDefault,
    borderRadius: 8, height: 56, paddingHorizontal: 16, marginBottom: 16,
    color: Colors.textPrimary, fontSize: 16,
  },
  textArea: { height: 90, paddingTop: 14, textAlignVertical: 'top' },
  clientScroll: { marginBottom: 8 },
  clientScrollContent: { gap: 8 },
  clientChip: {
    flexDirection: 'row', alignItems: 'center', gap: 6,
    paddingHorizontal: 14, paddingVertical: 10, borderRadius: 20,
    backgroundColor: Colors.bgSecondary, borderWidth: 1, borderColor: Colors.borderDefault,
  },
  clientChipActive: { backgroundColor: Colors.actionPrimary, borderColor: Colors.actionPrimary },
  clientChipText: { fontSize: 14, fontWeight: '600', color: Colors.textSecondary },
  clientChipTextActive: { color: Colors.textInverse },
  submitBtn: {
    backgroundColor: Colors.actionPrimary, height: 56, borderRadius: 8,
    justifyContent: 'center', alignItems: 'center', marginTop: 8,
  },
  submitBtnDisabled: { opacity: 0.7 },
  submitBtnText: { color: Colors.textInverse, fontSize: 16, fontWeight: '700', letterSpacing: 0.5 },
});
