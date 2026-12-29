/* =====================================================================
   FormulaireAccusation.js — Fenêtre « Accuser » (LB-011, décision D-002)
   =====================================================================
   Props :
     choix        : { suspects, objets, lieux } — listes de { id, nom }
                    (clé `accusation.choix` de l'état, spec §6.8)
     fiche        : la fiche de déduction du joueur (spec §6.5), pour
                    préremplir les listes avec les cases « validé »
     envoiEnCours : true pendant l'envoi (boutons désactivés)
     erreur       : message d'erreur du serveur, affiché dans la fenêtre

   Événements :
     confirmer({ suspect, objet, lieu }) — trois identifiants
     fermer()                            — Annuler, Échap ou clic hors fenêtre

   Méthodes appelées par le parent (via ref) : ouvrir(), fermer().

   Accessibilité : <dialog> ouvert par showModal() — le navigateur piège le
   focus dans la fenêtre, rend le reste de la page inerte et ferme avec Échap.
   ===================================================================== */

/** L'élément d'un groupe de la fiche, s'il est le SEUL coché « validé ». */
function seulValide(fiche, type, liste) {
  const groupe = (fiche || []).find((g) => g.type === type);
  const valides = groupe ? groupe.cases.filter((c) => c.etat === "valide") : [];
  if (valides.length !== 1) {
    return "";
  }
  const element = liste.find((e) => e.nom === valides[0].nom);
  return element ? element.id : "";
}

export default {
  name: "FormulaireAccusation",
  props: {
    choix: { type: Object, required: true },
    fiche: { type: Array, default: () => [] },
    envoiEnCours: { type: Boolean, default: false },
    erreur: { type: String, default: "" },
  },
  emits: ["confirmer", "fermer"],
  data() {
    return { suspect: "", objet: "", lieu: "" };
  },
  computed: {
    complet() {
      return Boolean(this.suspect && this.objet && this.lieu);
    },
  },
  methods: {
    ouvrir() {
      // Préremplissage : ce que le joueur a validé dans sa fiche (s'il a
      // tranché pour un seul élément), sinon rien. Il peut tout changer.
      this.suspect = seulValide(this.fiche, "suspects", this.choix.suspects);
      this.objet = seulValide(this.fiche, "objets", this.choix.objets);
      this.lieu = seulValide(this.fiche, "lieux", this.choix.lieux);
      this.$refs.fenetre.showModal();
    },
    fermer() {
      if (this.$refs.fenetre.open) {
        this.$refs.fenetre.close();
      }
    },
    annuler() {
      if (!this.envoiEnCours) {
        this.fermer();
        this.$emit("fermer");
      }
    },
    /** Échap : on laisse le navigateur fermer, sauf pendant l'envoi. */
    surEchap(evenement) {
      if (this.envoiEnCours) {
        evenement.preventDefault();
        return;
      }
      this.$emit("fermer");
    },
    /** Clic sur le fond assombri (en dehors du cadre) = Annuler. */
    surClicFond(evenement) {
      if (evenement.target === this.$refs.fenetre) {
        this.annuler();
      }
    },
    envoyer() {
      if (this.complet && !this.envoiEnCours) {
        this.$emit("confirmer", { suspect: this.suspect, objet: this.objet, lieu: this.lieu });
      }
    },
  },
  template: `
    <dialog ref="fenetre" class="accusation" aria-labelledby="titre-accusation"
            aria-describedby="avertissement-accusation"
            @cancel="surEchap" @click="surClicFond">
      <form class="accusation__cadre" @submit.prevent="envoyer">
        <span class="tampon accusation__tampon">Accusation</span>
        <h2 id="titre-accusation" class="accusation__titre">J'accuse…</h2>
        <p id="avertissement-accusation" class="accusation__avertissement">
          <strong>Une seule accusation.</strong> Si vous vous trompez, vous ne pourrez plus accuser
          dans cette enquête. Vos coéquipiers, eux, pourront encore trouver.
        </p>

        <label class="accusation__champ">
          <span>Le coupable</span>
          <select v-model.number="suspect" required>
            <option value="" disabled>Choisir un suspect</option>
            <option v-for="s in choix.suspects" :key="s.id" :value="s.id">{{ s.nom }}</option>
          </select>
        </label>
        <label class="accusation__champ">
          <span>avec l'outil du méfait</span>
          <select v-model.number="objet" required>
            <option value="" disabled>Choisir un outil</option>
            <option v-for="o in choix.objets" :key="o.id" :value="o.id">{{ o.nom }}</option>
          </select>
        </label>
        <label class="accusation__champ">
          <span>dans le lieu</span>
          <select v-model.number="lieu" required>
            <option value="" disabled>Choisir un lieu</option>
            <option v-for="l in choix.lieux" :key="l.id" :value="l.id">{{ l.nom }}</option>
          </select>
        </label>

        <p v-if="erreur" class="accusation__erreur" role="alert">{{ erreur }}</p>

        <div class="accusation__boutons">
          <button type="button" class="btn" :disabled="envoiEnCours" @click="annuler">Annuler</button>
          <button type="submit" class="btn btn--tampon" :disabled="!complet || envoiEnCours">
            {{ envoiEnCours ? "Vérification…" : "Confirmer l'accusation" }}
          </button>
        </div>
      </form>
    </dialog>
  `,
};
