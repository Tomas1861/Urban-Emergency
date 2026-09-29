<script setup>
defineProps({modelValue:{type:String,default:''},editing:Boolean,label:{type:String,default:'方案正文'}})
defineEmits(['update:modelValue'])
</script>
<template>
  <textarea v-if="editing" :value="modelValue" @input="$emit('update:modelValue',$event.target.value)" class="plan-editor" :aria-label="label" rows="22"/>
  <article v-else class="plan-document"><template v-for="(line,i) in modelValue.split('\n')" :key="i"><h2 v-if="line.startsWith('# ')">{{line.slice(2)}}</h2><h3 v-else-if="line.startsWith('## ')">{{line.slice(3)}}</h3><h4 v-else-if="line.startsWith('### ')">{{line.slice(4)}}</h4><p v-else-if="line" :class="{'document-note':line.startsWith('>')}">{{line.replace(/^> /,'')}}</p></template></article>
</template>
