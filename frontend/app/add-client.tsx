import React, { useState } from 'react';
import {
  View, Text, TextInput, TouchableOpacity, StyleSheet,
  ScrollView, KeyboardAvoidingView, Platform, ActivityIndicator, Alert,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { ArrowLeft, Building2 } from 'lucide-react-native';
import { Colors } from '../src/colors';
import { clientsApi } from '../src/api';

export default function AddClientScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{
    id?: string; name?: string; vat?: string; address?: string;
    contact?: string; phone?: string; email?: string;
  }>();

  const isEdit = !!params.id;
  const [name, setName] = useState(params.name || '');
  const [vat, setVat] = useState(params.vat || '');
  const [address, setAddress] = useState(params.address || '');
  const [contact, setContact] = useState(params.contact || '');
  const [phone, setPhone] = useState(params.phone || '');
  const [email, setEmail] = useState(params.email || '');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async () => {
    if (!name.trim()) {
      Alert.alert('Errore', 'Inserisci il nome del cliente');
      return;
    }

    setSubmitting(true);
    try {
      const data = {
        name: name.trim(),
        vat: vat.trim(),
        address: address.trim(),
        contact: contact.trim(),
        phone: phone.trim(),
        email: email.trim(),
      };
      if (isEdit) {
        await clientsApi.update(params.id!, data);
      } else {
        await clientsApi.create(data);
      }
      router.back();
    } catch (err: any) {
      Alert.alert('Errore', err.message || 'Impossibile salvare il cliente');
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
            <Text style={styles.title}>{isEdit ? 'Modifica Cliente' : 'Nuovo Cliente'}</Text>
            <View style={{ width: 44 }} />
          </View>

          {/* Icon */}
          <View style={styles.iconContainer}>
            <View style={styles.iconBg}>
              <Building2 size={36} color={Colors.textInverse} />
            </View>
          </View>

          {/* Form */}
          <Text style={styles.label}>NOME AZIENDA *</Text>
          <TextInput
            testID="client-name-input"
            style={styles.input}
            placeholder="Es: Logistica Rossi SRL"
            placeholderTextColor={Colors.textMuted}
            value={name}
            onChangeText={setName}
            autoCapitalize="words"
          />

          <Text style={styles.label}>PARTITA IVA</Text>
          <TextInput
            testID="client-vat-input"
            style={styles.input}
            placeholder="Es: IT12345678901"
            placeholderTextColor={Colors.textMuted}
            value={vat}
            onChangeText={setVat}
          />

          <Text style={styles.label}>INDIRIZZO</Text>
          <TextInput
            testID="client-address-input"
            style={styles.input}
            placeholder="Es: Via Roma 1, Milano"
            placeholderTextColor={Colors.textMuted}
            value={address}
            onChangeText={setAddress}
          />

          <Text style={styles.label}>CONTATTO</Text>
          <TextInput
            testID="client-contact-input"
            style={styles.input}
            placeholder="Es: Mario Rossi"
            placeholderTextColor={Colors.textMuted}
            value={contact}
            onChangeText={setContact}
          />

          <Text style={styles.label}>TELEFONO</Text>
          <TextInput
            testID="client-phone-input"
            style={styles.input}
            placeholder="Es: +39 333 1234567"
            placeholderTextColor={Colors.textMuted}
            value={phone}
            onChangeText={setPhone}
            keyboardType="phone-pad"
          />

          <Text style={styles.label}>EMAIL</Text>
          <TextInput
            testID="client-email-input"
            style={styles.input}
            placeholder="Es: info@logistica.it"
            placeholderTextColor={Colors.textMuted}
            value={email}
            onChangeText={setEmail}
            keyboardType="email-address"
            autoCapitalize="none"
          />

          {/* Submit */}
          <TouchableOpacity
            testID="save-client-btn"
            style={[styles.submitBtn, submitting && styles.submitBtnDisabled]}
            onPress={handleSubmit}
            disabled={submitting}
          >
            {submitting ? (
              <ActivityIndicator color={Colors.textInverse} />
            ) : (
              <Text style={styles.submitBtnText}>
                {isEdit ? 'AGGIORNA CLIENTE' : 'SALVA CLIENTE'}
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
  iconContainer: { alignItems: 'center', marginBottom: 24 },
  iconBg: {
    width: 72, height: 72, borderRadius: 20, backgroundColor: Colors.actionPrimary,
    justifyContent: 'center', alignItems: 'center',
    shadowColor: Colors.actionPrimary, shadowOffset: { width: 0, height: 6 }, shadowOpacity: 0.3, shadowRadius: 10, elevation: 6,
  },
  label: { fontSize: 12, fontWeight: '600', color: Colors.textMuted, letterSpacing: 1, marginBottom: 8, marginTop: 4 },
  input: {
    backgroundColor: Colors.bgSecondary, borderWidth: 1, borderColor: Colors.borderDefault,
    borderRadius: 8, height: 56, paddingHorizontal: 16, marginBottom: 16,
    color: Colors.textPrimary, fontSize: 16,
  },
  submitBtn: {
    backgroundColor: Colors.actionPrimary, height: 56, borderRadius: 8,
    justifyContent: 'center', alignItems: 'center', marginTop: 8,
    shadowColor: Colors.actionPrimary, shadowOffset: { width: 0, height: 4 }, shadowOpacity: 0.2, shadowRadius: 4, elevation: 2,
  },
  submitBtnDisabled: { opacity: 0.7 },
  submitBtnText: { color: Colors.textInverse, fontSize: 16, fontWeight: '700', letterSpacing: 0.5 },
});
