/* =====================================================================
   EcranResultat.js — Dénouement de l'enquête (LB-011)
   =====================================================================
   Affiché à la place du plateau quand la partie est finie (gagnée ou
   perdue), pour tous ses joueurs, y compris au rechargement de la page.

   Props :
     resultat    : clé `resultat` de l'état (spec §6.9) : statut, solution,
                   trouve_par, preuves, accusations, bilan
     titre       : titre de l'enquête
     urlListe    : adresse de « Mes parties »
     urlNouvelle : adresse de « Nouvelle enquête »

   Les noms, rôles et textes des cartes d'une enquête générée sont écrits par
   l'IA : ils portent la mention « Généré par IA » (règle IA n° 6, O7).
   ===================================================================== */

import ChatPortrait from "./ChatPortrait.js";
import PieceConviction from "./PieceConviction.js";

export default {
  name: "EcranResultat",
  components: { ChatPortrait, PieceConviction },
  props: {
    resultat: { type: Object, required: true },
    titre: { type: String, default: "" },
    urlListe: { type: String, default: "/parties/" },
    urlNouvelle: { type: String, default: "/parties/nouvelle/" },
  },
  computed: {
    gagnee() {
      return this.resultat.statut === "gagnee";
    },
    suspect() {
      return this.resultat.solution.suspect || { nom: "Inconnu", role: "", apparence: {} };
    },
  },
  mounted() {
    // Le titre reçoit le focus : un lecteur d'écran annonce tout de suite l'issue.
    this.$refs.titre.focus();
  },
  template: `
    <section class="resultat" :class="gagnee ? 'resultat--gagnee' : 'resultat--perdue'"
             aria-labelledby="titre-resultat">
      <header class="resultat__entete">
        <span class="tampon resultat__tampon">{{ gagnee ? "Affaire résolue" : "Affaire classée" }}</span>
        <p class="machine resultat__affaire">{{ titre }}</p>
        <h1 id="titre-resultat" ref="titre" tabindex="-1" class="resultat__titre">
          <template v-if="gagnee">Bravo, {{ resultat.trouve_par }} a démasqué le coupable !</template>
          <template v-else>Le coupable s'en tire cette fois…</template>
        </h1>
      </header>

      <div class="resultat__solution dossier">
        <span class="dossier__onglet">La vérité</span>
        <div class="resultat__portrait">
          <ChatPortrait :apparence="suspect.apparence" :label="'Portrait de ' + suspect.nom" />
        </div>
        <p class="resultat__phrase">
          C'était <strong>{{ suspect.nom }}</strong>,
          avec <strong>{{ resultat.solution.objet }}</strong>,
          dans <strong>{{ resultat.solution.lieu }}</strong>.
        </p>
        <p v-if="suspect.role" class="resultat__role machine">{{ suspect.role }}</p>
        <p class="mention-ia">Généré par IA</p>
      </div>

      <section class="resultat__bloc" aria-labelledby="titre-preuves">
        <h2 id="titre-preuves" class="titre-section">Les pièces qui le prouvaient</h2>
        <div class="pieces resultat__preuves">
          <div v-for="p in resultat.preuves" :key="p.code" class="resultat__preuve">
            <PieceConviction :carte="p" />
            <p class="machine texte-doux">{{ p.tiree ? "Tirée pendant l'enquête" : "Jamais tirée" }}</p>
          </div>
        </div>
        <p v-if="resultat.preuves.length" class="mention-ia">Textes des pièces : généré par IA</p>
      </section>

      <section class="resultat__bloc" aria-labelledby="titre-bilan">
        <h2 id="titre-bilan" class="titre-section">Bilan de l'enquête</h2>
        <ul class="resultat__bilan">
          <li><strong>{{ resultat.bilan.questions_posees }}</strong> question{{ resultat.bilan.questions_posees > 1 ? "s" : "" }} posée{{ resultat.bilan.questions_posees > 1 ? "s" : "" }}</li>
          <li><strong>{{ resultat.bilan.cartes_tirees }}</strong> pièce{{ resultat.bilan.cartes_tirees > 1 ? "s" : "" }} tirée{{ resultat.bilan.cartes_tirees > 1 ? "s" : "" }}</li>
          <li><strong>{{ resultat.bilan.accusations }}</strong> accusation{{ resultat.bilan.accusations > 1 ? "s" : "" }}</li>
        </ul>
        <ol class="resultat__accusations">
          <li v-for="(a, i) in resultat.accusations" :key="i">
            <span :class="a.correcte ? 'resultat__juste' : 'resultat__fausse'">{{ a.correcte ? "Juste" : "Fausse" }}</span>
            {{ a.joueur }} a accusé {{ a.suspect }}, avec {{ a.objet }}, dans {{ a.lieu }}.
          </li>
        </ol>
      </section>

      <div class="resultat__actions">
        <a class="btn btn--ambre" :href="urlNouvelle">Nouvelle enquête</a>
        <a class="btn" :href="urlListe">Mes parties</a>
      </div>
    </section>
  `,
};
