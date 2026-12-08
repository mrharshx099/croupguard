/**
 * Firestore Security Rules isolation & role tests.
 * Run via:
 *   cd firebase/tests && npm test
 * (Requires Firebase CLI + Java JDK installed for the Firestore Emulator.)
 */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { after, before, beforeEach, describe, it } = require("node:test");
const {
  assertFails,
  assertSucceeds,
  initializeTestEnvironment,
} = require("@firebase/rules-unit-testing");
const { doc, getDoc, setDoc, updateDoc } = require("firebase/firestore");

const PROJECT_ID = "demo-cropguard";
const RULES_PATH = path.resolve(__dirname, "..", "firestore.rules");

let testEnv;

before(async () => {
  testEnv = await initializeTestEnvironment({
    projectId: PROJECT_ID,
    firestore: {
      rules: fs.readFileSync(RULES_PATH, "utf8"),
      host: "127.0.0.1",
      port: 8080,
    },
  });
});

beforeEach(async () => {
  await testEnv.clearFirestore();
  await testEnv.withSecurityRulesDisabled(async (ctx) => {
    const db = ctx.firestore();
    await setDoc(doc(db, "farms", "farmA"), {
      ownerUid: "farmerA",
      name: "Farmer A Cotton Plot",
      crop: "cotton",
    });
    await setDoc(doc(db, "farms", "farmA", "readings", "r1"), {
      source: "esp32",
      soilMoisturePct: 55,
    });
    await setDoc(doc(db, "farms", "farmA", "assessments", "a1"), {
      highestLevel: "medium",
    });
    await setDoc(doc(db, "farms", "farmA", "alerts", "al1"), {
      diseaseId: "bacterial_blight",
      read: false,
    });
    await setDoc(doc(db, "farms", "farmA", "leaf_images", "img1"), {
      ownerUid: "farmerA",
      storageKey: "farmerA/farmA/img1.jpg",
    });
    await setDoc(doc(db, "devices", "esp32-1"), {
      ownerUid: "farmerA",
      farmId: "farmA",
      apiKeyHash: "secret-hash",
    });
    await setDoc(doc(db, "disease_rules", "cotton__bacterial_blight"), {
      crop: "cotton",
      verified: false,
    });
    await setDoc(doc(db, "weather_cache", "21.00_75.56"), {
      tempC: 28,
    });
  });
});

after(async () => {
  if (testEnv) {
    await testEnv.cleanup();
  }
});

describe("CropGuard Firestore Security Rules", () => {
  it("allows farmerA to read own farm, readings, assessments, leaf_images, and mark alert read", async () => {
    const dbA = testEnv.authenticatedContext("farmerA").firestore();
    await assertSucceeds(getDoc(doc(dbA, "farms", "farmA")));
    await assertSucceeds(getDoc(doc(dbA, "farms", "farmA", "readings", "r1")));
    await assertSucceeds(getDoc(doc(dbA, "farms", "farmA", "assessments", "a1")));
    await assertSucceeds(getDoc(doc(dbA, "farms", "farmA", "leaf_images", "img1")));
    await assertSucceeds(
      updateDoc(doc(dbA, "farms", "farmA", "alerts", "al1"), { read: true })
    );
  });

  it("blocks farmerB from reading or modifying farmerA's farm and subcollections", async () => {
    const dbB = testEnv.authenticatedContext("farmerB").firestore();
    await assertFails(getDoc(doc(dbB, "farms", "farmA")));
    await assertFails(updateDoc(doc(dbB, "farms", "farmA"), { name: "Hijacked" }));
    await assertFails(getDoc(doc(dbB, "farms", "farmA", "readings", "r1")));
    await assertFails(getDoc(doc(dbB, "farms", "farmA", "assessments", "a1")));
    await assertFails(getDoc(doc(dbB, "farms", "farmA", "alerts", "al1")));
    await assertFails(getDoc(doc(dbB, "farms", "farmA", "leaf_images", "img1")));
    await assertFails(getDoc(doc(dbB, "devices", "esp32-1")));
  });

  it("blocks farmer from self-assigning admin role or writing disease_rules", async () => {
    const dbB = testEnv.authenticatedContext("farmerB").firestore();
    await assertFails(
      setDoc(doc(dbB, "users", "farmerB"), { role: "admin" })
    );
    await assertSucceeds(
      setDoc(doc(dbB, "users", "farmerB"), { role: "farmer" })
    );
    await assertFails(
      setDoc(doc(dbB, "disease_rules", "cotton__bacterial_blight"), {
        verified: true,
      })
    );
  });

  it("allows admin claim to read farms and edit disease_rules, while blocking direct weather_cache access", async () => {
    const dbAdmin = testEnv
      .authenticatedContext("admin1", { admin: true })
      .firestore();
    await assertSucceeds(getDoc(doc(dbAdmin, "farms", "farmA")));
    await assertSucceeds(
      setDoc(doc(dbAdmin, "disease_rules", "cotton__bacterial_blight"), {
        crop: "cotton",
        verified: true,
      })
    );
    await assertFails(getDoc(doc(dbAdmin, "weather_cache", "21.00_75.56")));
  });
});
